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
    # paid is good news (green), canceling is destructive (red outline), the rest is ink
    ACTION_BUTTON_CLASSES = {
        Invoice.STATUS.paid: "btn-success",
        Invoice.STATUS.canceled: "btn-danger",
    }
    DEFAULT_BUTTON_CLASS = "btn-primary"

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
        button_class = self.ACTION_BUTTON_CLASSES.get(
            self.initial.get("status"), self.DEFAULT_BUTTON_CLASS
        )
        self.helper.layout = Layout(
            "status",
            Div(
                # crispy's Submit always adds btn-primary: a plain button keeps the chosen colour
                HTML(
                    f'<button type="submit" name="save" class="btn {button_class}">'
                    "{{ form.action_label }}</button>"
                ),
                HTML(
                    '<a class="btn btn-outline-primary" href="{{ invoice.company.get_absolute_url }}">'
                    '{% load i18n %}{% trans "Back to invoices" %}</a>'
                ),
                css_class="confirm-actions",
            ),
        )


class InvoiceReopenForm(forms.Form):
    show_correction_notice = forms.BooleanField(
        label=_("Mention “corrected version” on the invoice"),
        help_text=_("The invoice will say it replaces the version sent earlier."),
        required=False,
    )

    def __init__(self, *args, request=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.include_media = False
        self.helper.layout = Layout(
            "show_correction_notice",
            Div(
                HTML(
                    '<button type="submit" name="save" class="btn btn-primary">'
                    '{% load i18n %}{% trans "Reopen invoice" %}</button>'
                ),
                HTML(
                    '<a class="btn btn-outline-primary" href="{{ invoice.company.get_absolute_url }}">'
                    '{% load i18n %}{% trans "Back to invoices" %}</a>'
                ),
                css_class="confirm-actions",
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
                HTML(
                    '<a class="btn btn-outline-primary" href="{{ invoice.company.get_absolute_url }}">'
                    '{% load i18n %}{% trans "Back to invoices" %}</a>'
                ),
                css_class="confirm-actions",
            ),
        )
