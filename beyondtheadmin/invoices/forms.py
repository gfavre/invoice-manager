from django import forms
from django.utils.translation import gettext_lazy as _

from crispy_forms.helper import FormHelper
from crispy_forms.layout import HTML, Div, Layout, Submit

from .models import Invoice


class BaseInvoiceForm(forms.ModelForm):
    class Meta:
        model = Invoice
        fields = ("company", "client")

    def __init__(self, *args, **kwargs):
        companies = kwargs.pop("companies", None)
        clients = kwargs.pop("clients", None)
        super().__init__(*args, **kwargs)
        if companies is not None:
            self.fields["company"].queryset = companies
        if clients is not None:
            self.fields["client"].queryset = clients
        self.helper = FormHelper()
        self.helper.add_input(Submit("submit", _("Submit")))


class InvoiceStatusForm(forms.ModelForm):
    ACTION_LABELS = {
        Invoice.STATUS.paid: _("Confirm payment received"),
        Invoice.STATUS.canceled: _("Cancel invoice"),
        Invoice.STATUS.sent: _("Mark as sent by post"),
    }

    class Meta:
        model = Invoice
        fields = ("status",)
        widgets = {"status": forms.HiddenInput}

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.action_label = self.ACTION_LABELS.get(self.initial.get("status"), _("Save"))
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.include_media = False
        self.helper.layout = Layout(
            "status",
            Div(
                Submit("save", self.action_label),
                HTML(
                    '<a class="btn btn-secondary" href="{{ invoice.company.get_absolute_url }}">'
                    '{% load i18n %}{% trans "Back to invoices" %}</a>'
                ),
            ),
        )


class EmailForm(forms.Form):
    subject = forms.CharField(max_length=255)
    message = forms.CharField(widget=forms.Textarea)

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.include_media = False

        self.helper.layout = Layout(
            "subject",
            "message",
            Div(
                Submit("save", _("Send")),
            ),
        )
