import io
from unittest.mock import MagicMock, patch

from django.core.files.storage import default_storage
from django.test import TestCase

import pytest
from PyPDF2 import PdfReader

from beyondtheadmin.clients.tests.factories import ClientFactory
from beyondtheadmin.companies.tests.factories import CompanyFactory

from ..models import Invoice
from ..pdf import build_content_for_pdf, generate_pdf, regenerate_invoice_pdfs
from .factories import InvoiceFactory, InvoiceLineFactory


class BuildContentForPdfTests(TestCase):
    """Unit tests: check the rendered HTML, no browser involved."""

    def test_includes_qrbill_section_and_pagination_script_when_qr_bill_is_set(self):
        invoice = InvoiceFactory()
        InvoiceLineFactory(invoice=invoice)
        assert invoice.qr_bill  # sanity: the factory did produce a QR-bill

        content = build_content_for_pdf(invoice, domain_name="example.com")

        self.assertIn('id="qrbill"', content)
        self.assertIn("qrbillReady", content)

    def test_omits_qrbill_section_when_no_qr_bill(self):
        invoice = InvoiceFactory()
        invoice.qr_bill = ""
        invoice.save(update_version=False)

        content = build_content_for_pdf(invoice, domain_name="example.com")

        self.assertNotIn('id="qrbill"', content)


class BankDetailsVisibilityTests(TestCase):
    """Unit tests: the "Coordonnées bancaires" section's visibility rules."""

    def test_shown_when_company_setting_is_enabled(self):
        company = CompanyFactory(show_bank_details=True)
        invoice = InvoiceFactory(company=company, client=ClientFactory(country="CH"))

        content = build_content_for_pdf(invoice, domain_name="example.com")

        self.assertIn('id="bank"', content)

    def test_hidden_when_company_setting_is_disabled_and_client_is_swiss(self):
        company = CompanyFactory(show_bank_details=False)
        invoice = InvoiceFactory(company=company, client=ClientFactory(country="CH"))

        content = build_content_for_pdf(invoice, domain_name="example.com")

        self.assertNotIn('id="bank"', content)

    def test_shown_when_company_setting_is_disabled_but_client_is_foreign(self):
        # A foreign client's bank generally can't process a Swiss QR-bill, so the
        # plain-text IBAN/BIC must show regardless of the company's preference.
        company = CompanyFactory(show_bank_details=False)
        invoice = InvoiceFactory(company=company, client=ClientFactory(country="FR"))

        content = build_content_for_pdf(invoice, domain_name="example.com")

        self.assertIn('id="bank"', content)


class GeneratePdfTests(TestCase):
    """Unit tests: Playwright is mocked out, no real browser involved."""

    def _mock_playwright(self, mock_sync_playwright, page=None):
        page = page or MagicMock()
        browser = MagicMock()
        browser.new_page.return_value = page
        playwright = MagicMock()
        playwright.chromium.launch.return_value = browser
        mock_sync_playwright.return_value.__enter__.return_value = playwright
        return browser, page

    @patch("beyondtheadmin.invoices.pdf._qrbill_offset_mm")
    @patch("beyondtheadmin.invoices.pdf.sync_playwright")
    def test_returns_pdf_bytes_produced_by_the_page(self, mock_sync_playwright, mock_offset_mm):
        # No marker found (e.g. no QR-bill on this invoice): single render pass, no composing.
        mock_offset_mm.return_value = None
        page = MagicMock()
        page.pdf.return_value = b"%PDF-fake-bytes"
        browser, page = self._mock_playwright(mock_sync_playwright, page=page)

        result = generate_pdf("<html></html>")

        self.assertEqual(result, b"%PDF-fake-bytes")
        page.emulate_media.assert_called_once_with(media="print")
        page.set_content.assert_called_once_with("<html></html>", wait_until="networkidle")
        page.wait_for_function.assert_called_once()
        page.pdf.assert_called_once()
        page.evaluate.assert_not_called()
        browser.close.assert_called_once()

    @patch("beyondtheadmin.invoices.pdf._compose_qrbill")
    @patch("beyondtheadmin.invoices.pdf._qrbill_offset_mm")
    @patch("beyondtheadmin.invoices.pdf.sync_playwright")
    def test_composes_the_qrbill_onto_the_content_when_present(
        self, mock_sync_playwright, mock_offset_mm, mock_compose
    ):
        # A QR-bill is present: content is re-rendered without it, the QR-bill is
        # rendered on its own, and pdf.py composes them itself (rather than
        # trying to get the browser's own pagination to land it just right).
        # offset=250 leaves only 47mm (297-250) on its page - not enough for the
        # 105mm-tall QR-bill, so a blank page also needs to be rendered and composed.
        mock_offset_mm.return_value = 250
        mock_compose.return_value = b"%PDF-composed"
        page = MagicMock()
        page.pdf.side_effect = [
            b"%PDF-probe",
            b"%PDF-content-only",
            b"%PDF-qrbill-only",
            b"%PDF-blank-page",
        ]
        browser, page = self._mock_playwright(mock_sync_playwright, page=page)

        content = "<html><body><svg>fake qr-bill</svg></body></html>"
        result = generate_pdf(content)

        self.assertEqual(result, b"%PDF-composed")
        self.assertEqual(page.pdf.call_count, 4)
        page.evaluate.assert_called_once()
        self.assertIn("qrbill", page.evaluate.call_args[0][0])
        mock_compose.assert_called_once_with(
            b"%PDF-content-only", b"%PDF-qrbill-only", 250, b"%PDF-blank-page"
        )

    @patch("beyondtheadmin.invoices.pdf._qrbill_offset_mm")
    @patch("beyondtheadmin.invoices.pdf.sync_playwright")
    def test_returns_the_probe_pdf_when_no_svg_can_be_found(
        self, mock_sync_playwright, mock_offset_mm
    ):
        # Marker found but no <svg> in the content is unexpected - fail safe rather
        # than crash, returning what was already successfully rendered.
        mock_offset_mm.return_value = 250
        page = MagicMock()
        page.pdf.return_value = b"%PDF-probe"
        browser, page = self._mock_playwright(mock_sync_playwright, page=page)

        result = generate_pdf("<html><body>no svg here</body></html>")

        self.assertEqual(result, b"%PDF-probe")
        page.pdf.assert_called_once()

    @patch("beyondtheadmin.invoices.pdf.sync_playwright")
    def test_returns_none_and_still_closes_browser_when_qrbill_never_becomes_ready(
        self, mock_sync_playwright
    ):
        page = MagicMock()
        page.wait_for_function.side_effect = TimeoutError("qrbillReady was never set")
        browser, page = self._mock_playwright(mock_sync_playwright, page=page)

        result = generate_pdf("<html></html>")

        self.assertIsNone(result)
        browser.close.assert_called_once()

    @patch("beyondtheadmin.invoices.pdf.sync_playwright")
    def test_returns_none_when_browser_launch_fails(self, mock_sync_playwright):
        playwright = MagicMock()
        playwright.chromium.launch.side_effect = RuntimeError("no chromium binary")
        mock_sync_playwright.return_value.__enter__.return_value = playwright

        result = generate_pdf("<html></html>")

        self.assertIsNone(result)


class RegenerateInvoicePdfsTests(TestCase):
    """Unit tests: Invoice.generate_latest_pdf is mocked, no browser involved."""

    def test_reports_success_when_a_pdf_is_produced(self):
        invoice = InvoiceFactory()

        def fake_generate(self):
            self.add_pdf(b"%PDF-fake", self.version)

        with patch.object(Invoice, "generate_latest_pdf", autospec=True) as mock_generate:
            mock_generate.side_effect = fake_generate
            succeeded, failed = regenerate_invoice_pdfs([invoice])

        self.assertEqual(succeeded, [invoice.code])
        self.assertEqual(failed, [])

    def test_reports_failure_when_generation_raises(self):
        invoice = InvoiceFactory()

        with patch.object(Invoice, "generate_latest_pdf", autospec=True) as mock_generate:
            mock_generate.side_effect = RuntimeError("boom")
            succeeded, failed = regenerate_invoice_pdfs([invoice])

        self.assertEqual(succeeded, [])
        self.assertEqual(failed, [invoice.code])

    def test_reports_failure_when_no_pdf_is_produced(self):
        # generate_latest_pdf() completing without raising isn't enough on its own -
        # e.g. generate_pdf() can return None (logged, not raised) and leave no PDF.
        invoice = InvoiceFactory()

        with patch.object(Invoice, "generate_latest_pdf", autospec=True):
            succeeded, failed = regenerate_invoice_pdfs([invoice])

        self.assertEqual(succeeded, [])
        self.assertEqual(failed, [invoice.code])

    def test_continues_with_the_rest_after_one_invoice_fails(self):
        ok_invoice = InvoiceFactory()
        failing_invoice = InvoiceFactory()

        def fake_generate(self):
            if self.pk == failing_invoice.pk:
                raise RuntimeError("boom")
            self.add_pdf(b"%PDF-fake", self.version)

        with patch.object(Invoice, "generate_latest_pdf", autospec=True) as mock_generate:
            mock_generate.side_effect = fake_generate
            succeeded, failed = regenerate_invoice_pdfs([ok_invoice, failing_invoice])

        self.assertEqual(succeeded, [ok_invoice.code])
        self.assertEqual(failed, [failing_invoice.code])


class ArchivePdfBeforeOverwriteTests(TestCase):
    """Unit tests: regenerating archives the previous PDF for non-draft invoices."""

    @staticmethod
    def _fake_generate(self):
        self.add_pdf(b"%PDF-new", self.version)

    def test_archives_the_previous_pdf_for_a_sent_invoice(self):
        invoice = InvoiceFactory(status=Invoice.STATUS.sent)
        invoice.add_pdf(b"%PDF-original", invoice.version)

        with patch.object(Invoice, "generate_latest_pdf", autospec=True) as mock_generate:
            mock_generate.side_effect = self._fake_generate
            regenerate_invoice_pdfs([invoice])

        _, archived_names = default_storage.listdir("invoices/archive")
        self.assertEqual(len(archived_names), 1)
        with default_storage.open(f"invoices/archive/{archived_names[0]}") as archived_file:
            self.assertEqual(archived_file.read(), b"%PDF-original")

    def test_does_not_archive_for_a_draft_invoice(self):
        invoice = InvoiceFactory(status=Invoice.STATUS.draft)
        invoice.add_pdf(b"%PDF-original", invoice.version)

        with patch.object(Invoice, "generate_latest_pdf", autospec=True) as mock_generate:
            mock_generate.side_effect = self._fake_generate
            regenerate_invoice_pdfs([invoice])

        self.assertFalse(default_storage.exists("invoices/archive"))

    def test_does_not_archive_when_there_is_no_previous_pdf(self):
        invoice = InvoiceFactory(status=Invoice.STATUS.sent)  # nothing generated yet

        with patch.object(Invoice, "generate_latest_pdf", autospec=True) as mock_generate:
            mock_generate.side_effect = self._fake_generate
            regenerate_invoice_pdfs([invoice])

        self.assertFalse(default_storage.exists("invoices/archive"))

    def test_skips_regeneration_if_archiving_fails(self):
        # Fails safe: better to skip the update than risk losing the only copy.
        invoice = InvoiceFactory(status=Invoice.STATUS.sent)
        invoice.add_pdf(b"%PDF-original", invoice.version)

        with patch(
            "beyondtheadmin.invoices.pdf.default_storage.save",
            side_effect=OSError("disk full"),
        ):
            with patch.object(Invoice, "generate_latest_pdf", autospec=True) as mock_generate:
                mock_generate.side_effect = self._fake_generate
                succeeded, failed = regenerate_invoice_pdfs([invoice])

        self.assertEqual(succeeded, [])
        self.assertEqual(failed, [invoice.code])
        mock_generate.assert_not_called()


@pytest.mark.integration
@pytest.mark.django_db
class TestGeneratePdfIntegration:
    """Integration tests: render with a real headless Chromium.

    Regression tests for the blank-page bug: the QR-bill (fixed 105mm tall,
    see qrbill.bill.BILL_HEIGHT) must land flush on the bottom of page 1 if
    there is room, otherwise page 2 - never spill onto an unwanted extra
    blank page.
    """

    @staticmethod
    def _minimal_company(**kwargs):
        # CompanyFactory fills in an invoice note and a signature by default - real
        # optional sections that add height. Turning them off gives a deterministic,
        # genuinely minimal letterhead for these tests. iban is NOT cleared here: it's
        # also the QR-bill's own account number, and an empty one silently means no
        # QR-bill gets generated at all - which would make these tests pass trivially
        # without ever exercising the QR-bill placement logic they're meant to check.
        from beyondtheadmin.companies.tests.factories import CompanyFactory

        return CompanyFactory(invoice_note="", signature_text="", signature_image=None, **kwargs)

    @staticmethod
    def _assert_no_blank_pages(pdf_bytes):
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for index, page in enumerate(reader.pages):
            assert page.extract_text().strip(), f"page {index} appears blank"

    def test_short_invoice_does_not_get_an_extra_blank_page(self, chromium_available):
        invoice = InvoiceFactory(company=self._minimal_company())
        InvoiceLineFactory.create_batch(2, invoice=invoice)
        assert invoice.qr_bill  # sanity: without this, the test passes vacuously
        content = build_content_for_pdf(invoice, domain_name="example.com")

        pdf_bytes = generate_pdf(content)

        assert pdf_bytes is not None
        assert pdf_bytes.startswith(b"%PDF")
        # Short content plus the QR-bill's own 105mm never needs more than 2 pages;
        # a 3rd would mean a bug pushed the QR-bill somewhere wasteful.
        reader = PdfReader(io.BytesIO(pdf_bytes))
        assert len(reader.pages) <= 2
        self._assert_no_blank_pages(pdf_bytes)

    def test_long_invoice_does_not_get_an_extra_blank_page(self, chromium_available):
        invoice = InvoiceFactory(company=self._minimal_company())
        # Small fixed amounts: 60 lines is enough to overflow to a second page,
        # but random fuzzy amounts (up to 1000 x 10 each) could overflow the
        # invoice total's DB precision (7 digits, 2 decimals).
        InvoiceLineFactory.create_batch(60, invoice=invoice, price_per_unit=1, quantity=1)
        assert invoice.qr_bill  # sanity: without this, the test passes vacuously
        content = build_content_for_pdf(invoice, domain_name="example.com")

        pdf_bytes = generate_pdf(content)

        assert pdf_bytes is not None
        self._assert_no_blank_pages(pdf_bytes)
