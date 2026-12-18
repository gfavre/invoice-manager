from decimal import Decimal
from unittest.mock import patch

from django.test import TestCase
from django.utils.translation import override

from beyondtheadmin.users.tests.factories import UserFactory

from ..models import Invoice
from ..pdf import build_content_for_pdf
from ..serializers import InvoiceListSerializer
from .factories import InvoiceFactory, InvoiceLineFactory


class InvoiceReopenModelTests(TestCase):
    def setUp(self):
        self.invoice = InvoiceFactory()
        InvoiceLineFactory(invoice=self.invoice, quantity=Decimal("2"), price_per_unit=100)
        self.invoice.refresh_from_db()
        self.invoice.set_sent()
        self.code = self.invoice.code
        self.sent_date = self.invoice.sent_date
        self.total = self.invoice.total
        self.version = self.invoice.version

    def test_back_to_draft_under_the_same_code(self):
        count = self.invoice.client.invoice_current_count

        self.invoice.reopen()
        self.invoice.refresh_from_db()
        self.invoice.client.refresh_from_db()

        self.assertTrue(self.invoice.is_draft)
        self.assertEqual(self.invoice.code, self.code)
        self.assertEqual(self.invoice.client.invoice_current_count, count)

    def test_records_what_the_client_received(self):
        self.invoice.reopen(show_correction_notice=True)
        self.invoice.refresh_from_db()

        self.assertTrue(self.invoice.is_reopened)
        self.assertEqual(self.invoice.replaced_sent_date, self.sent_date)
        self.assertEqual(self.invoice.replaced_total, self.total)
        self.assertTrue(self.invoice.show_correction_notice)
        self.assertIsNone(self.invoice.sent_date)

    def test_new_version_keeps_the_sent_pdf(self):
        self.invoice.add_pdf(b"%PDF sent", self.version)

        self.invoice.reopen()

        self.assertGreater(self.invoice.version, self.version)
        self.assertTrue(self.invoice.pdfs.filter(version=self.version).exists())
        self.assertIsNone(self.invoice.latest_pdf)

    def test_sending_again_replaces_the_sent_date(self):
        self.invoice.reopen()
        self.invoice.set_sent()

        self.assertGreater(self.invoice.sent_date, self.sent_date)
        self.assertEqual(self.invoice.replaced_sent_date, self.sent_date)

    def test_amount_can_change(self):
        self.invoice.reopen()
        self.assertFalse(self.invoice.total_changed_since_reopening)

        InvoiceLineFactory(invoice=self.invoice, quantity=Decimal("1"), price_per_unit=50)

        self.assertTrue(self.invoice.total_changed_since_reopening)

    def test_only_a_sent_invoice_can_be_reopened(self):
        for status in (Invoice.STATUS.draft, Invoice.STATUS.paid, Invoice.STATUS.canceled):
            with self.subTest(status=status):
                invoice = InvoiceFactory(status=status)
                with self.assertRaises(ValueError):
                    invoice.reopen()

    def test_duplicate_is_not_a_correction(self):
        self.invoice.reopen(show_correction_notice=True)

        duplicate = self.invoice.duplicate()

        self.assertFalse(duplicate.is_reopened)
        self.assertFalse(duplicate.show_correction_notice)
        self.assertIsNone(duplicate.replaced_total)


class InvoiceCorrectionNoticeTests(TestCase):
    def setUp(self):
        self.invoice = InvoiceFactory()
        self.invoice.set_sent()

    def _render(self):
        with override("en"):
            return build_content_for_pdf(self.invoice, domain_name="testserver")

    def test_notice_when_asked(self):
        self.invoice.reopen(show_correction_notice=True)

        self.assertIn("correction-notice", self._render())

    def test_no_notice_by_default(self):
        self.invoice.reopen()

        self.assertNotIn("correction-notice", self._render())


class InvoiceReopenViewTests(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.invoice = InvoiceFactory()
        self.user.companies.add(self.invoice.company)
        self.client.force_login(self.user)
        self.invoice.set_sent()

    def test_confirmation_warns_about_the_accounts(self):
        with override("en"):
            response = self.client.get(self.invoice.get_reopen_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Watch out for the accounts")
        self.assertContains(response, 'name="show_correction_notice"')

    def test_reopens_and_opens_the_editor(self):
        response = self.client.post(
            self.invoice.get_reopen_url(), {"show_correction_notice": "on"}
        )
        self.invoice.refresh_from_db()

        self.assertRedirects(response, self.invoice.get_edit_url(), fetch_redirect_response=False)
        self.assertTrue(self.invoice.is_draft)
        self.assertTrue(self.invoice.show_correction_notice)

    def test_correction_notice_is_optional(self):
        self.client.post(self.invoice.get_reopen_url(), {})
        self.invoice.refresh_from_db()

        self.assertTrue(self.invoice.is_draft)
        self.assertFalse(self.invoice.show_correction_notice)

    def test_paid_invoice_is_not_reopened(self):
        self.invoice.set_paid()

        response = self.client.post(self.invoice.get_reopen_url(), {})
        self.invoice.refresh_from_db()

        self.assertRedirects(
            response, self.invoice.get_absolute_url(), fetch_redirect_response=False
        )
        self.assertTrue(self.invoice.is_paid)

    def test_other_users_invoice_is_not_found(self):
        stranger = UserFactory()
        stranger.companies.add(InvoiceFactory().company)
        self.client.force_login(stranger)

        response = self.client.post(self.invoice.get_reopen_url(), {})

        self.assertEqual(response.status_code, 404)

    @patch("beyondtheadmin.invoices.views.dashboard.send_invoice_email")
    def test_send_page_warns_when_the_amount_changed(self, send_invoice_email):
        self.invoice.reopen()
        InvoiceLineFactory(invoice=self.invoice)

        with override("en"):
            response = self.client.get(self.invoice.get_send_url())

        self.assertContains(response, 'id="reissue-warning"')
        self.assertContains(response, "now amounts to")

    def test_list_offers_reopening_sent_invoices(self):
        keys = [
            action["key"]
            for action in InvoiceListSerializer(self.invoice).get_actions(self.invoice)
        ]

        self.assertIn(InvoiceListSerializer.ACTION_REOPEN, keys)
