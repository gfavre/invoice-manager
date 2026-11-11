from unittest.mock import MagicMock, PropertyMock, patch

from django.core import mail
from django.test import TestCase

from ..models import Invoice
from ..tasks import regenerate_invoice_pdfs_task, send_invoice_email
from .factories import InvoiceFactory


class RegenerateInvoicePdfsTaskTests(TestCase):
    @patch("beyondtheadmin.invoices.tasks.regenerate_invoice_pdfs")
    def test_emails_a_summary_with_succeeded_and_failed_codes(self, mock_regenerate):
        invoice = InvoiceFactory()
        mock_regenerate.return_value = (["ok-1"], ["broken-1"])

        # Calling the task directly (not .delay()) runs it synchronously in-process,
        # without needing a real Celery broker.
        regenerate_invoice_pdfs_task(invoice_ids=[invoice.id], user_email="staff@example.com")

        mock_regenerate.assert_called_once()
        self.assertEqual(len(mail.outbox), 1)
        email = mail.outbox[0]
        self.assertEqual(email.to, ["staff@example.com"])
        self.assertIn("ok-1", email.body)
        self.assertIn("broken-1", email.body)

    @patch("beyondtheadmin.invoices.tasks.regenerate_invoice_pdfs")
    def test_reports_zero_failures_cleanly(self, mock_regenerate):
        invoice = InvoiceFactory()
        mock_regenerate.return_value = (["ok-1"], [])

        regenerate_invoice_pdfs_task(invoice_ids=[invoice.id], user_email="staff@example.com")

        email = mail.outbox[0]
        self.assertIn("Regenerated 1 of 1", email.body)
        self.assertNotIn("Failed:", email.body)


@patch("beyondtheadmin.invoices.tasks.EmailMessage.attach_file")
@patch.object(Invoice, "latest_pdf", new_callable=PropertyMock, return_value=MagicMock())
class SendInvoiceEmailTaskTests(TestCase):
    def setUp(self) -> None:
        self.invoice = InvoiceFactory()
        self.invoice.set_sent()

    def test_records_when_the_email_went_out(self, *mocks):
        send_invoice_email(self.invoice.pk, "Invoice", "Hello")

        self.invoice.refresh_from_db()
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(self.invoice.status, Invoice.STATUS.sent)
        self.assertIsNotNone(self.invoice.email_sent_date)
        self.assertIsNone(self.invoice.last_reminder_date)

    def test_reminder_records_last_reminder_date(self, *mocks):
        sent_date = self.invoice.sent_date
        send_invoice_email(self.invoice.pk, "Reminder", "Hello", reminder=True)

        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.sent_date, sent_date)
        self.assertIsNotNone(self.invoice.last_reminder_date)
        self.assertIsNone(self.invoice.email_sent_date)

    def test_task_queued_for_a_draft_marks_it_sent(self, *mocks):
        self.invoice.set_draft()
        send_invoice_email(self.invoice.pk, "Invoice", "Hello")

        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.STATUS.sent)
        self.assertIsNotNone(self.invoice.email_sent_date)


class SendInvoiceEmailTaskFailureTests(TestCase):
    def setUp(self) -> None:
        self.invoice = InvoiceFactory()
        self.invoice.set_sent()

    def test_failed_sending_puts_invoice_back_to_draft(self):
        send_invoice_email.on_failure(
            Exception("boom"), "task-id", (str(self.invoice.pk), "Invoice", "Hello"), {}, None
        )

        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.STATUS.draft)
        self.assertIsNone(self.invoice.sent_date)

    def test_failed_reminder_keeps_invoice_sent(self):
        send_invoice_email.on_failure(
            Exception("boom"),
            "task-id",
            (str(self.invoice.pk), "Reminder", "Hello"),
            {"reminder": True},
            None,
        )

        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.STATUS.sent)

    def test_failure_after_email_went_out_keeps_invoice_sent(self):
        self.invoice.set_email_sent()
        send_invoice_email.on_failure(
            Exception("boom"), "task-id", (str(self.invoice.pk), "Invoice", "Hello"), {}, None
        )

        self.invoice.refresh_from_db()
        self.assertEqual(self.invoice.status, Invoice.STATUS.sent)
