import io
import logging
import os
import zipfile

from django.core.mail import EmailMessage
from django.utils.text import slugify

from anymail.exceptions import AnymailError
from PyPDF2 import PdfMerger

from config import celery_app

from .models import Invoice
from .pdf import generate_pdf as generate_pdf_invoice
from .pdf import regenerate_invoice_pdfs


logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=17, soft_time_limit=20)
def generate_pdf(self, invoice_id, version, content):
    """Generate latest PDF for invoice."""
    try:
        invoice: Invoice = Invoice.objects.get(id=invoice_id)
        generated_pdf = generate_pdf_invoice(content)
        if generated_pdf is None:
            self.retry(countdown=2**self.request.retries)
        else:
            invoice.add_pdf(generated_pdf, version)
    except Invoice.DoesNotExist:
        return


class SendInvoiceEmailTask(celery_app.Task):
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Called once all retries are exhausted."""
        call_kwargs = dict(zip(("invoice_id", "subject", "message", "reminder"), args), **kwargs)
        if call_kwargs.get("reminder"):
            return
        invoice = Invoice.objects.filter(
            id=call_kwargs["invoice_id"], status=Invoice.STATUS.sent, email_sent_date__isnull=True
        ).first()
        if invoice:
            logger.error(f"Invoice {invoice.pk} could not be sent, back to draft: {exc}")
            invoice.set_sending_failed()


@celery_app.task(bind=True, base=SendInvoiceEmailTask, max_retries=17, soft_time_limit=30)
def send_invoice_email(self, invoice_id, subject, message, reminder=False):
    """Send an invoice email (or a reminder). The invoice is already marked as sent,
    this records when the email actually went out."""
    try:
        invoice = Invoice.objects.get(id=invoice_id)
    except Invoice.DoesNotExist:
        logger.warning(f"Invoice {invoice_id} does not exist")
        return

    bcc = []
    if invoice.company.bcc_email:
        bcc.append(invoice.company.bcc_email)
    reply_to = []
    if not invoice.company.override_default_from_email:
        reply_to.append(invoice.company.from_email)
    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=invoice.company.invoice_from_email,
        to=[invoice.client.full_contact_email],
        reply_to=reply_to,
        bcc=bcc,
    )
    if not invoice.latest_pdf:
        try:
            invoice.generate_latest_pdf()
        except Exception as exc:
            self.retry(countdown=2**self.request.retries, exc=exc)

    email.attach_file(invoice.latest_pdf.path, "application/pdf")
    try:
        email.send()
    except AnymailError as exc:
        self.retry(countdown=2**self.request.retries, exc=exc)
    if reminder:
        invoice.set_reminder_sent()
        return
    if invoice.is_draft:
        # queued before invoices were marked as sent by the view
        invoice.set_sent()
    invoice.set_email_sent()


@celery_app.task(bind=True, max_retries=3, soft_time_limit=120)
def merge_pdfs_task(self, invoice_ids, user_email):
    """Merge the latest generated PDF of each invoice and email the result."""
    invoices = Invoice.objects.filter(id__in=invoice_ids)

    merger = PdfMerger()
    for invoice in invoices:
        if invoice.latest_generated_pdf and invoice.latest_generated_pdf.name:
            with invoice.latest_generated_pdf.open("rb") as pdf_file:
                merger.append(pdf_file)

    buffer = io.BytesIO()
    merger.write(buffer)
    merger.close()

    email = EmailMessage(
        subject="Merged invoices PDF",
        body="Please find attached the merged PDF of the invoices you selected.",
        to=[user_email],
    )
    email.attach("merged_invoices.pdf", buffer.getvalue(), "application/pdf")
    try:
        email.send()
    except AnymailError as exc:
        self.retry(countdown=2**self.request.retries, exc=exc)


@celery_app.task(bind=True, max_retries=3, soft_time_limit=120)
def download_pdfs_task(self, invoice_ids, user_email):
    """Zip the latest generated PDF of each invoice and email the result."""
    invoices = Invoice.objects.filter(id__in=invoice_ids).order_by("displayed_date")

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as zip_file:
        for invoice in invoices:
            if invoice.latest_generated_pdf and invoice.latest_generated_pdf.name:
                filename = os.path.basename(invoice.latest_generated_pdf.name)
                with invoice.latest_generated_pdf.open("rb") as pdf_file:
                    zip_file.writestr(f"{slugify(invoice.id)}_{filename}", pdf_file.read())

    email = EmailMessage(
        subject="Invoices ZIP export",
        body="Please find attached the ZIP of the invoices you selected.",
        to=[user_email],
    )
    email.attach("invoices.zip", buffer.getvalue(), "application/zip")
    try:
        email.send()
    except AnymailError as exc:
        self.retry(countdown=2**self.request.retries, exc=exc)


@celery_app.task(bind=True, max_retries=3, soft_time_limit=300)
def regenerate_invoice_pdfs_task(self, invoice_ids, user_email):
    """Regenerate each invoice's PDF and email a summary to the requesting user."""
    invoices = Invoice.objects.filter(id__in=invoice_ids)
    succeeded, failed = regenerate_invoice_pdfs(invoices)

    lines = [f"Regenerated {len(succeeded)} of {len(succeeded) + len(failed)} invoice PDF(s)."]
    if succeeded:
        lines.append("Succeeded: " + ", ".join(succeeded))
    if failed:
        lines.append("Failed: " + ", ".join(failed))

    email = EmailMessage(
        subject="Invoice PDF regeneration",
        body="\n".join(lines),
        to=[user_email],
    )
    try:
        email.send()
    except AnymailError as exc:
        self.retry(countdown=2**self.request.retries, exc=exc)
