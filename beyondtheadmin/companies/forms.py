from django import forms
from django.template import TemplateSyntaxError
from django.utils.translation import gettext_lazy as _

from crispy_forms.helper import FormHelper
from crispy_forms.layout import HTML, ButtonHolder, Column, Fieldset, Layout, Row, Submit

from .models import EMAIL_TEMPLATE_ENGINE, EmailTemplate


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
