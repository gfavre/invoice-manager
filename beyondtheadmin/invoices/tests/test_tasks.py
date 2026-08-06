from unittest.mock import patch

from django.core import mail
from django.test import TestCase

from ..tasks import regenerate_invoice_pdfs_task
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
