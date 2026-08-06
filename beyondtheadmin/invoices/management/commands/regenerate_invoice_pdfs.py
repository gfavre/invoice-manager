from django.core.management.base import BaseCommand, CommandError

from beyondtheadmin.invoices.models import Invoice
from beyondtheadmin.invoices.pdf import regenerate_invoice_pdfs


class Command(BaseCommand):
    help = (
        "Regenerate the PDF of one or more invoices, using their current "
        "company/client data (not a snapshot from when the invoice was issued - "
        "see build_content_for_pdf). Overwrites the stored PDF for each invoice's "
        "current version."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "codes",
            nargs="+",
            metavar="CODE",
            help="Invoice code(s) to regenerate (the 'Numéro de la facture' shown on the invoice).",
        )
        parser.add_argument(
            "--dry-run",
            action="store_true",
            help="List the matching invoices without regenerating anything.",
        )

    def handle(self, *args, **options):
        codes = options["codes"]
        dry_run = options["dry_run"]

        invoices = list(Invoice.objects.filter(code__in=codes).order_by("code"))
        found_codes = {invoice.code for invoice in invoices}
        for code in set(codes) - found_codes:
            self.stderr.write(
                self.style.WARNING(f"No invoice found with code '{code}', skipping.")
            )

        if not invoices:
            raise CommandError("No matching invoices found.")

        if dry_run:
            for invoice in invoices:
                self.stdout.write(f"Would regenerate {invoice.code} (version {invoice.version})")
            return

        succeeded, failed = regenerate_invoice_pdfs(invoices)
        for code in succeeded:
            self.stdout.write(self.style.SUCCESS(f"OK: {code}"))
        for code in failed:
            self.stderr.write(self.style.ERROR(f"Failed: {code}"))

        if failed:
            raise CommandError(f"Failed to regenerate: {', '.join(failed)}")
