from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _

from .models import Invoice, InvoiceLine, InvoicePDF
from .tasks import download_pdfs_task, merge_pdfs_task, regenerate_invoice_pdfs_task


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine


class InvoicePDFInline(admin.TabularInline):
    model = InvoicePDF
    readonly_fields = ["pdf", "version"]


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    actions = ["download_pdfs", "merge_pdfs", "regenerate_pdfs"]
    date_hierarchy = "displayed_date"
    fields = (
        ("status", "status_changed"),
        ("sent_date", "email_sent_date", "last_reminder_date"),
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
    readonly_fields = [
        "status_changed",
        "total",
        "version",
        "sent_date",
        "email_sent_date",
        "last_reminder_date",
    ]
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

    @admin.action(description="Download selected PDFs as a ZIP file (sent by email)")
    def download_pdfs(self, request, queryset):
        """
        Admin action to download all selected invoice PDFs as a ZIP file.

        Runs asynchronously and the result is emailed to the requesting
        user, since doing it synchronously can time out once many
        invoices are selected.
        """
        invoice_ids = list(queryset.values_list("id", flat=True))
        download_pdfs_task.delay(invoice_ids, request.user.email)
        self.message_user(
            request,
            _("The ZIP export has started, you will receive an email with the file shortly."),
        )

    @admin.action(description="Merge selected PDFs into one (sent by email)")
    def merge_pdfs(self, request, queryset):
        """
        Admin action to merge all selected invoice PDFs into a single PDF file.

        The merge runs asynchronously and the result is emailed to the
        requesting user, since doing it synchronously can time out once
        many invoices are selected.
        """
        invoice_ids = list(queryset.values_list("id", flat=True))
        merge_pdfs_task.delay(invoice_ids, request.user.email)
        self.message_user(
            request,
            _("The merge has started, you will receive an email with the merged PDF shortly."),
        )

    @admin.action(description="Regenerate selected invoices' PDFs (sent by email)")
    def regenerate_pdfs(self, request, queryset):
        """
        Admin action to regenerate the PDF of each selected invoice, using its
        current company/client data (not a snapshot from when it was issued -
        see build_content_for_pdf) - overwrites the stored PDF for that
        invoice's current version.

        Runs asynchronously and a summary is emailed to the requesting user,
        since doing it synchronously can time out once many invoices are selected.
        """
        invoice_ids = list(queryset.values_list("id", flat=True))
        regenerate_invoice_pdfs_task.delay(invoice_ids, request.user.email)
        self.message_user(
            request,
            _(
                "PDF regeneration has started, you will receive an email "
                "with a summary shortly."
            ),
        )
