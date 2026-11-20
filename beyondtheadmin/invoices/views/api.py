from django.db import transaction
from django.db.models import Count, Q
from django.db.models.functions import ExtractYear
from django.http import Http404
from django.shortcuts import get_object_or_404
from django.utils.text import gettext_lazy as _
from django.utils.timezone import now

from rest_framework import generics, permissions, viewsets

from beyondtheadmin.api.filters import DatatablesFilterAndPanesBackend
from beyondtheadmin.clients.models import Client
from beyondtheadmin.companies.models import Company

from .. import serializers
from ..models import Invoice, InvoiceLine, InvoicePDF
from ..pdf import build_content_for_pdf
from ..tasks import generate_pdf


class InvoiceListFiltersMixin:
    filter_backends = (DatatablesFilterAndPanesBackend,)

    class Meta:
        datatables_extra_json = ("get_search_panes",)

    def get_search_panes(self):
        invoices = self.get_queryset()
        clients = (
            Client.objects.filter(invoices__in=invoices)
            .annotate(invoice_count=Count("invoices"))
            .order_by("company_name", "contact_last_name")
        )
        invoice_status = (
            invoices.values("status").annotate(total=Count("status")).order_by("total")
        )
        current_date = now().date()
        waiting_invoices_qs = invoices.filter(
            due_date__gte=current_date, status=Invoice.STATUS.sent
        )
        overdue_invoices_qs = invoices.filter(
            due_date__lt=current_date, status=Invoice.STATUS.sent
        )
        invoice_years = (
            invoices.exclude(displayed_date__isnull=True)
            .annotate(year=ExtractYear("displayed_date"))
            .values("year")
            .annotate(total=Count("id"))
            .order_by("-year")
        )

        return "searchPanes", {
            "options": {
                "client": [
                    {
                        "label": client.name,
                        "value": client.id,
                        "count": client.invoice_count,
                        "total": client.invoice_count,
                    }
                    for client in clients
                ],
                "status": [
                    {
                        "label": Invoice.STATUS[i_status.get("status")],
                        "value": i_status.get("status"),
                        "count": i_status.get("total"),
                        "total": i_status.get("total"),
                    }
                    for i_status in invoice_status
                ],
                "overdue": [
                    {
                        "label": _("Waiting"),
                        "value": "waiting",
                        "count": waiting_invoices_qs.count(),
                        "total": waiting_invoices_qs.count(),
                    },
                    {
                        "label": _("Overdue"),
                        "value": "overdue",
                        "count": overdue_invoices_qs.count(),
                        "total": overdue_invoices_qs.count(),
                    },
                ],
                "year": [
                    {
                        "label": invoice_year.get("year"),
                        "value": invoice_year.get("year"),
                        "count": invoice_year.get("total"),
                        "total": invoice_year.get("total"),
                    }
                    for invoice_year in invoice_years
                ],
            }
        }


class InvoiceViewSet(InvoiceListFiltersMixin, viewsets.ModelViewSet):
    queryset = Invoice.objects.all()
    serializer_class = serializers.InvoiceSerializer

    def get_object(self):
        return super().get_object()

    def get_queryset(self):
        return (
            Invoice.objects.filter(
                Q(company__users=self.request.user) | Q(created_by=self.request.user)  # type: ignore
            )
            .exclude(status=Invoice.STATUS.canceled)
            .distinct()
            .select_related("client", "company")
        )

    def get_serializer_class(self):
        if self.action == "list":
            return serializers.InvoiceListSerializer
        return self.serializer_class


class CompanyInvoiceListView(InvoiceListFiltersMixin, generics.ListAPIView):
    serializer_class = serializers.InvoiceListSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        company_obj = get_object_or_404(
            Company, pk=self.kwargs.get("company_pk"), users=self.request.user
        )
        return Invoice.objects.filter(company=company_obj).select_related("client")


class InvoiceLineViewSet(viewsets.ModelViewSet):
    serializer_class = serializers.InvoiceLineSerializer

    def get_queryset(self):
        if "invoice_pk" not in self.kwargs:
            raise Http404()
        return InvoiceLine.objects.filter(invoice_id=self.kwargs["invoice_pk"])

    def perform_create(self, serializer):
        serializer.save(invoice_id=self.kwargs["invoice_pk"])


class InvoicePDFViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = serializers.InvoicePDFSerializer
    lookup_field = "version"

    def get_queryset(self):
        if "invoice_pk" not in self.kwargs:
            raise Http404()
        return InvoicePDF.objects.filter(invoice_id=self.kwargs["invoice_pk"])

    def get_object(self):
        try:
            version = int(self.kwargs["version"])
            return self.get_queryset().get(version=version)
        except InvoicePDF.DoesNotExist:
            invoice = get_object_or_404(Invoice, pk=self.kwargs["invoice_pk"])
            if not invoice.code:
                invoice.save(generate_code=True)
            elif invoice.version != version:
                raise Http404()
            invoice_pdf = InvoicePDF.objects.create(invoice=invoice, version=version)
            content = build_content_for_pdf(invoice)
            transaction.on_commit(
                lambda: generate_pdf.delay(
                    invoice_id=str(invoice.id), version=version, content=content
                )
            )
            return invoice_pdf
        except ValueError:
            raise Http404()
