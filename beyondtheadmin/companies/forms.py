from django import forms
from django.template import TemplateSyntaxError
from django.utils.translation import gettext_lazy as _

from colorfield.widgets import ColorWidget
from crispy_forms.helper import FormHelper
from crispy_forms.layout import HTML, ButtonHolder, Column, Field, Fieldset, Layout, Row, Submit

from .models import EMAIL_TEMPLATE_ENGINE, Company, EmailTemplate


class CompanyForm(forms.ModelForm):
    class Media:
        js = (
            "https://cdn.jsdelivr.net/npm/vue/dist/vue.js",
            "js/companies-form.js",
            # "js/bootstrap-autocomplete.min.js",
            # "js/companies-autocomplete.js",
        )

    class Meta:
        model = Company
        exclude = ["status", "created", "modified"]

        widgets = {
            "contrast_color": ColorWidget(),
            "address": forms.Textarea(attrs={"rows": 2}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.include_media = False
        self.helper.layout = Layout(
            Fieldset(
                _("Contact"),
                Field("name"),
                Field("address"),
                Row(
                    Column(Field("country"), css_class="col-md-4"),
                    Column(Field("zip_code"), css_class="col-md-2"),
                    Column(Field("city")),
                ),
                "phone",
                "additional_phone",
                "email",
                "website",
                css_class="border-left-info shadow",
            ),
            Fieldset(
                _("Business"),
                Field("vat_id"),
                Row(
                    Column(
                        Field("iban", **{"v-model": "iban", ":class": "classIbanValid"}),
                        css_class="col-md-6",
                    ),
                    Column("name_for_bank", css_class="col-md-6"),
                ),
                Row(
                    Column(Field("bank", v_model="bank", rows=3), css_class="col-9"),
                    Column(Field("bic", v_model="swift"), css_class="col"),
                ),
                css_class="border-left-warning shadow",
            ),
            Fieldset(
                _("Invoices"),
                "logo",
                "contrast_color",
                "invoice_note",
                "signature_text",
                "signature_image",
                "email_signature",
                "from_email",
                "bcc_email",
                "thanks",
                css_class="border-left-primary shadow",
            ),
            ButtonHolder(Submit("submit", _("Save")), css_class="confirm-actions"),
        )


class EmailTemplateForm(forms.ModelForm):
    TEXT_FIELDS = ("invoice_subject", "invoice_message", "reminder_subject", "reminder_message")

    class Meta:
        model = EmailTemplate
        fields = (
            "name",
            "language",
            "is_default",
            "invoice_subject",
            "invoice_message",
            "reminder_subject",
            "reminder_message",
        )
        widgets = {
            "invoice_message": forms.Textarea(attrs={"rows": 12}),
            "reminder_message": forms.Textarea(attrs={"rows": 12}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.helper = FormHelper()
        self.helper.form_tag = False
        self.helper.include_media = False
        self.helper.layout = Layout(
            Row(
                Column("name", css_class="col-md-6"),
                Column("language", css_class="col-md-3"),
                Column("is_default", css_class="col-md-3"),
            ),
            HTML('{% include "companies/_email_template_placeholders.html" %}'),
            Fieldset(_("Invoice"), "invoice_subject", "invoice_message"),
            Fieldset(_("Reminder"), "reminder_subject", "reminder_message"),
            ButtonHolder(Submit("submit", _("Save")), css_class="confirm-actions"),
        )

    def clean(self):
        cleaned_data = super().clean()
        for field in self.TEXT_FIELDS:
            if cleaned_data.get(field):
                try:
                    EMAIL_TEMPLATE_ENGINE.from_string(cleaned_data[field])
                except TemplateSyntaxError as error:
                    self.add_error(field, _("Invalid placeholder: %(error)s") % {"error": error})
        return cleaned_data
