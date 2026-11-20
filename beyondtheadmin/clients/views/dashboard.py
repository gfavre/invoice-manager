import uuid

from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Count, Max, Q, Sum
from django.shortcuts import get_object_or_404
from django.urls import reverse_lazy
from django.utils.timezone import now
from django.utils.translation import gettext_lazy as _
from django.views.generic import DeleteView, ListView, TemplateView

from model_utils import Choices

from beyondtheadmin.companies.models import Company
from beyondtheadmin.dashboard.permissions import HasCompanyMixin
from beyondtheadmin.invoices.models import Invoice

from ..models import Client


def is_valid_uuid(val):
    try:
        uuid.UUID(str(val))
        return True
    except ValueError:
        return False


class ClientAppView(LoginRequiredMixin, HasCompanyMixin, TemplateView):
    template_name = "clients_app/index.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        company_pk = self.request.GET.get("company")
        if company_pk:
            company = get_object_or_404(Company, pk=company_pk, users=self.request.user)
            context["company_id"] = company.pk
        if "pk" in self.kwargs:
            context["client_id"] = self.kwargs["pk"]
            context["client"] = get_object_or_404(
                Client, pk=self.kwargs["pk"], company__users=self.request.user
            )
        invoice_param = self.request.GET.get("invoice", None)
        if invoice_param:
            context["redirect_to_invoice"] = 1
            if is_valid_uuid(invoice_param):
                try:
                    invoice = Invoice.objects.get(
                        pk=invoice_param, company__users=self.request.user
                    )
                    if not invoice.check_rights(self.request.user):
                        raise Invoice.DoesNotExist()
                    success_url = invoice.get_edit_url()
                    context["company_id"] = invoice.company_id
                except Invoice.DoesNotExist:
                    success_url = reverse_lazy("invoices:create")
            else:
                success_url = reverse_lazy("invoices:create")
        else:
            context["redirect_to_invoice"] = 0
            success_url = reverse_lazy("clients:list")
        context["success_url"] = success_url
        return context


class ClientDeleteView(LoginRequiredMixin, HasCompanyMixin, DeleteView):
    model = Client
    success_url = reverse_lazy("clients:list")
    template_name = "clients/confirm_delete.html"

    def get_queryset(self):
        return Client.objects.filter(company__users=self.request.user)


class ClientListView(LoginRequiredMixin, HasCompanyMixin, ListView):
    model = Client
    template_name = "clients/list.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["has_multiple_companies"] = self.request.user.companies.count() > 1
        context["sort_options"] = self.SORT_OPTIONS
        return context

    # client-side sort keys of the list (data-sort-* attributes of the rows)
    SORT_OPTIONS = Choices(
        ("name", _("Name")),
        ("last_invoice", _("Last invoice")),
        ("open_total", _("Amount to collect")),
    )

    def get_queryset(self):
        sent = Q(invoices__status=Invoice.STATUS.sent)
        return (
            Client.objects.filter(company__users=self.request.user)
            .select_related("company")
            .annotate(
                last_invoice=Max(
                    "invoices__displayed_date",
                    filter=~Q(invoices__status=Invoice.STATUS.canceled),
                ),
                open_total=Sum("invoices__total", filter=sent),
                overdue_count=Count(
                    "invoices", filter=sent & Q(invoices__due_date__lt=now().date())
                ),
            )
        )
