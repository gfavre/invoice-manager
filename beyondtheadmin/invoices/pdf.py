import io
import logging
import re

from django.conf import settings
from django.contrib.sites.models import Site
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.http import HttpRequest
from django.template.loader import render_to_string
from django.test import override_settings
from django.utils.timezone import now

import fitz
from playwright.sync_api import sync_playwright

# pypdf (PyPDF2's actively maintained successor) rather than PyPDF2 for this: PyPDF2
# 3.0.1's merge_page()/add_blank_page() produced corrupt output when composing the
# QR-bill onto invoice pages (confirmed while building this - not a Chromium/print
# issue). PyPDF2 is still used elsewhere in the app (e.g. admin.py's merge action).
from pypdf import PdfReader, PdfWriter

from .models import Invoice


logger = logging.getLogger(__name__)

QRBILL_READY_EXPRESSION = "document.documentElement.dataset.qrbillReady === 'true'"
QRBILL_MARKER_TEXT = "QRBILLPAGEMARKER"

# A4 size in CSS px, matching the 120dpi Chromium's print pipeline actually uses for
# layout here (confirmed empirically: a `width: 210mm` element measured 992px live,
# i.e. 210mm at 120dpi, not the 794px the standard 96dpi CSS reference would give).
# Playwright's default viewport (1280x720) is a different, unrelated size, so leaving
# it as-is would make Chromium lay the page out for that width instead of the printed
# page's - matching the viewport to the real page size avoids that mismatch.
PDF_VIEWPORT_WIDTH_PX = 992
PDF_VIEWPORT_HEIGHT_PX = 1403

PAGE_HEIGHT_MM = 297
QRBILL_HEIGHT_MM = 105
MM_PER_PT = 25.4 / 72

PDF_MARGIN = {"top": "0", "bottom": "0", "left": "0", "right": "0"}

QRBILL_ONLY_HTML = """<!DOCTYPE html>
<html><head><style>
  @page {{ size: 210mm 105mm; margin: 0; }}
  html, body {{ margin: 0; padding: 0; }}
  svg {{ display: block; width: 210mm; height: 105mm; }}
</style></head><body>{svg}</body></html>"""

BLANK_A4_HTML = """<!DOCTYPE html>
<html><head><style>@page { size: 210mm 297mm; margin: 0; }</style></head><body></body></html>"""


def build_content_for_pdf(invoice: Invoice, domain_name=None, use_https=True):
    if not domain_name:
        domain_name = Site.objects.get(pk=settings.SITE_ID).domain
    context = {"object": invoice, "invoice": invoice}
    request = HttpRequest()
    request.path = invoice.get_absolute_url()
    request.method = "GET"
    request.META["SERVER_NAME"] = domain_name
    request.META["SERVER_PORT"] = use_https and 443 or 80
    request.META["HTTP_X_FORWARDED_PROTO"] = use_https and "https" or "http"
    with override_settings(ALLOWED_HOSTS=[domain_name]):
        return render_to_string("invoices/detail.html", context=context, request=request)


def _qrbill_offset_mm(pdf_bytes):
    """How far (mm) into its own page the content-end marker sits, or None if not found.

    The marker sits in normal flow just before #qrbill (which has
    page-break-inside:avoid), so this is content's true, unbiased end position -
    not skewed by whether #qrbill itself got pushed to a fresh page.

    Not necessarily the *last* page: not being inside #qrbill, the marker can
    render on an earlier, shared page even when #qrbill itself would get pushed
    to a fresh one right after (checked page by page since it's a unique marker,
    so wherever it's found is unambiguously the right place).
    """
    with fitz.open(stream=pdf_bytes, filetype="pdf") as doc:
        for pdf_page in doc:
            matches = pdf_page.search_for(QRBILL_MARKER_TEXT)
            if matches:
                return max(rect.y0 for rect in matches) * MM_PER_PT
    return None


def _render_pdf(playwright_page, html_content):
    playwright_page.set_content(html_content, wait_until="networkidle")
    playwright_page.wait_for_function(QRBILL_READY_EXPRESSION, timeout=15000)
    return playwright_page.pdf(print_background=True, prefer_css_page_size=True, margin=PDF_MARGIN)


def _render_qrbill_only_pdf(playwright_page, svg_markup):
    playwright_page.set_content(QRBILL_ONLY_HTML.format(svg=svg_markup), wait_until="networkidle")
    return playwright_page.pdf(print_background=True, prefer_css_page_size=True, margin=PDF_MARGIN)


def _compose_qrbill(content_pdf_bytes, qrbill_pdf_bytes, offset_mm, blank_page_pdf_bytes=None):
    """Place the QR-bill flush against the bottom of a page.

    Composes the final PDF ourselves with PyPDF2 rather than fighting the
    browser's print pagination for pixel/mm-perfect placement (that turned out
    to be unreliable in practice - Chromium's print-time layout repeatedly
    didn't match what was measured or requested beforehand). PDF coordinates
    put the origin at the page's bottom-left, so merging the QR-bill's own
    page (already exactly 210x105mm, nothing else on it) at (0, 0) onto a
    target page naturally lands it flush at the bottom with no transform math.

    blank_page_pdf_bytes must be provided whenever the QR-bill needs a fresh
    page of its own (i.e. `offset_mm` leaves less than QRBILL_HEIGHT_MM free).
    It's rendered by the caller via Playwright rather than with PyPDF2's own
    add_blank_page(): that method doesn't initialize a content stream on the
    page it creates, and merge_page() silently/visibly breaks on it (confirmed
    while building this) - a real, fully-formed PDF page doesn't have that problem.
    """
    content_reader = PdfReader(io.BytesIO(content_pdf_bytes))
    qrbill_page = PdfReader(io.BytesIO(qrbill_pdf_bytes)).pages[0]

    writer = PdfWriter()
    for existing_page in content_reader.pages:
        writer.add_page(existing_page)

    if (PAGE_HEIGHT_MM - offset_mm) < QRBILL_HEIGHT_MM:
        blank_page = PdfReader(io.BytesIO(blank_page_pdf_bytes)).pages[0]
        writer.add_page(blank_page)

    writer.pages[-1].merge_page(qrbill_page)

    buffer = io.BytesIO()
    writer.write(buffer)
    return buffer.getvalue()


def generate_pdf(content):
    try:
        with sync_playwright() as playwright:
            browser = playwright.chromium.launch()
            try:
                page = browser.new_page(
                    viewport={"width": PDF_VIEWPORT_WIDTH_PX, "height": PDF_VIEWPORT_HEIGHT_PX}
                )
                page.emulate_media(media="print")

                pdf_bytes = _render_pdf(page, content)

                # If there's a QR-bill, find where content naturally ends (independent
                # of #qrbill's own page-break-inside:avoid), strip #qrbill out, and
                # re-render the content alone so it can be composed precisely below.
                offset_mm = _qrbill_offset_mm(pdf_bytes)
                if offset_mm is None:
                    return pdf_bytes

                svg_match = re.search(r"<svg[\s\S]*?</svg>", content)
                if not svg_match:
                    return pdf_bytes

                page.evaluate(
                    "var el = document.getElementById('qrbill'); if (el) { el.remove(); }"
                )
                content_only_pdf = page.pdf(
                    print_background=True, prefer_css_page_size=True, margin=PDF_MARGIN
                )
                qrbill_only_pdf = _render_qrbill_only_pdf(page, svg_match.group(0))

                blank_page_pdf = None
                if (PAGE_HEIGHT_MM - offset_mm) < QRBILL_HEIGHT_MM:
                    page.set_content(BLANK_A4_HTML, wait_until="networkidle")
                    blank_page_pdf = page.pdf(
                        print_background=True, prefer_css_page_size=True, margin=PDF_MARGIN
                    )

                return _compose_qrbill(
                    content_only_pdf, qrbill_only_pdf, offset_mm, blank_page_pdf
                )
            finally:
                browser.close()
    except Exception:
        logger.exception("Failed to generate invoice PDF")
        return None


def _archive_pdf_before_overwrite(invoice):
    """Keep a copy of the invoice's currently stored PDF before it gets overwritten.

    Only for non-draft invoices: a draft has no external "truth" (nothing sent to
    anyone yet) to preserve. For anything already sent, silently overwriting the
    stored PDF would remove the only record of what the client may have actually
    received - Swiss bookkeeping's audit-trail principle (art. 957a CO) wants
    changes to an already-recorded document kept, not erased.
    """
    if invoice.status == invoice.STATUS.draft:
        return
    existing = invoice.latest_pdf
    if not existing or not existing.name:
        return

    timestamp = now().strftime("%Y%m%d%H%M%S")
    archive_name = f"invoices/archive/{invoice.code}_v{invoice.version}_{timestamp}.pdf"
    with existing.open("rb") as existing_file:
        default_storage.save(archive_name, ContentFile(existing_file.read()))


def regenerate_invoice_pdfs(invoices):
    """Regenerate the PDF of each invoice, for its current version.

    Uses each invoice's *current* company/client data (not a snapshot from
    when it was issued - see build_content_for_pdf) and overwrites the
    stored PDF for that invoice's current version - after archiving a copy
    of whatever was already stored, for any invoice beyond draft status
    (see _archive_pdf_before_overwrite).

    Shared by the admin action and the `regenerate_invoice_pdfs` management
    command, so error handling/reporting only lives in one place.

    Returns (succeeded, failed): lists of invoice codes.
    """
    succeeded, failed = [], []
    for invoice in invoices:
        try:
            _archive_pdf_before_overwrite(invoice)
            invoice.generate_latest_pdf()
        except Exception:
            logger.exception("Failed to regenerate PDF for invoice %s", invoice.code)
            failed.append(invoice.code)
            continue

        if invoice.latest_pdf:
            succeeded.append(invoice.code)
        else:
            failed.append(invoice.code)

    return succeeded, failed
