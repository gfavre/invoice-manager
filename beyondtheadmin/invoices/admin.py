import os
import zipfile

from django.contrib import admin
from django.http import HttpResponse
from django.urls import reverse
from django.utils.html import format_html
from django.utils.text import slugify
from django.utils.translation import gettext_lazy as _

from PyPDF2 import PdfMerger

from .models import Invoice, InvoiceLine, InvoicePDF


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine


class InvoicePDFInline(admin.TabularInline):
    model = InvoicePDF
    readonly_fields = ["pdf", "version"]


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    actions = ["download_pdfs", "merge_pdfs"]
    date_hierarchy = "displayed_date"
    fields = (
        ("status", "status_changed"),
        ("company", "client"),
        "code",
        "displayed_date",
        "due_date",
        "title",
        ("period_start", "period_end"),
        "description",
        "vat_rate",
        "total",
        "qr_bill",
        "version",
    )
    inlines = [InvoiceLineInline, InvoicePDFInline]
    list_display = (
        "id",
        "code",
        "company",
        "client",
        "total",
        "displayed_date",
        "status",
        "user_link",
    )
    list_filter = ("status", "company", "client")
    raw_id_fields = ("company", "client")
    readonly_fields = ["status_changed", "total", "version"]
    search_fields = (
        "code",
        "company__name",
        "client__company_name",
        "client__contact_first_name",
        "client__contact_last_name",
        "total",
        "id",
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.select_related("created_by", "company", "client")

    @admin.display(
        description=_("Created by"),
        ordering="created_by__email",
    )
    def user_link(self, obj):
        if not obj.created_by:
            return ""
        url = reverse("admin:users_user_change", args=[obj.created_by.id])
        return format_html('<a href="{}">{}</a>', url, obj.created_by)

    @admin.action(description="Download selected PDFs as a ZIP file")
    def download_pdfs(self, request, queryset):
        """
        Admin action to download all selected invoice PDFs as a ZIP file.
        """
        # Create a temporary zip file
        zip_filename = "invoices.zip"
        queryset = queryset.order_by("displayed_date")
        with zipfile.ZipFile(zip_filename, "w") as zip_file:
            for invoice in queryset:
                if invoice.latest_generated_pdf and invoice.latest_generated_pdf.name:
                    # Get the full path of the file
                    file_path = invoice.latest_generated_pdf.path
                    if os.path.exists(file_path):
                        # Add file to the zip with a clean name
                        zip_file.write(
                            file_path,
                            arcname=f"{slugify(invoice.id)}_{os.path.basename(file_path)}",
                        )

        # Prepare the file for download
        with open(zip_filename, "rb") as f:
            response = HttpResponse(f.read(), content_type="application/zip")
            response["Content-Disposition"] = f"attachment; filename={zip_filename}"

        # Cleanup the temporary zip file
        os.remove(zip_filename)
        return response

    @admin.action(description="Merge selected PDFs into one")
    def merge_pdfs(self, request, queryset):
        """
        Admin action to merge all selected invoice PDFs into a single PDF file.
        """
        merger = PdfMerger()

        # Add each PDF to the merger
        for invoice in queryset:
            if invoice.latest_generated_pdf and invoice.latest_generated_pdf.name:
                file_path = invoice.latest_generated_pdf.path
                if os.path.exists(file_path):
                    merger.append(file_path)

        # Prepare the merged PDF for download
        response = HttpResponse(content_type="application/pdf")
        response["Content-Disposition"] = 'attachment; filename="merged_invoices.pdf"'

        # Write the merged PDF to the response
        merger.write(response)
        merger.close()

        return response
