from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils.functional import cached_property
from django.views.generic import CreateView, DeleteView, UpdateView

from ..forms import EmailTemplateForm
from ..models import EMAIL_TEMPLATE_PLACEHOLDERS, Company, EmailTemplate


class UserEmailTemplateMixin(LoginRequiredMixin):
    model = EmailTemplate

    def get_queryset(self):
        return EmailTemplate.objects.filter(company__users=self.request.user).select_related(
            "company"
        )

    def get_success_url(self):
        return self.object.company.detail_url

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["placeholders"] = EMAIL_TEMPLATE_PLACEHOLDERS
        return context


class EmailTemplateCreateView(UserEmailTemplateMixin, CreateView):
    form_class = EmailTemplateForm
    template_name = "companies/email_template_form.html"

    @cached_property
    def company(self):
        return get_object_or_404(Company, pk=self.kwargs["company_pk"], users=self.request.user)

    def get_initial(self):
        """Duplicating a text starts from a copy of it (`?from=<pk>`)."""
        initial = super().get_initial()
        source_id = self.request.GET.get(EmailTemplate.DUPLICATE_PARAM)
        if source_id:
            try:
                source = self.company.email_templates.get(pk=source_id)
            except (EmailTemplate.DoesNotExist, ValidationError):
                return initial
            initial["language"] = source.language
            for field in EmailTemplateForm.TEXT_FIELDS:
                initial[field] = getattr(source, field)
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["company"] = self.company
        return context

    def form_valid(self, form):
        form.instance.company = self.company
        return super().form_valid(form)


class EmailTemplateUpdateView(UserEmailTemplateMixin, UpdateView):
    form_class = EmailTemplateForm
    template_name = "companies/email_template_form.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["company"] = self.object.company
        return context


class EmailTemplateDeleteView(UserEmailTemplateMixin, DeleteView):
    template_name = "companies/email_template_confirm_delete.html"

    def get_queryset(self):
        return super().get_queryset().annotate(clients_count=Count("clients"))
