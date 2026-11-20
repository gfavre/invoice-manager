"""Default email texts every company starts with: a formal and an informal address
in each UI language. Formal is the default one."""
from django.conf import settings
from django.utils import translation
from django.utils.translation import gettext_lazy as _


INVOICE_SUBJECT = _("Invoice {{ invoice_code }} from {{ company }}")
REMINDER_SUBJECT = _("Reminder - Invoice {{ invoice_code }} from {{ company }}")

FORMAL = {
    "name": _("Formal"),
    "is_default": True,
    "invoice_subject": INVOICE_SUBJECT,
    "invoice_message": _(
        "Dear {{ first_name }} {{ last_name }},\n"
        "\n"
        "I hope you are well. Please find attached invoice {{ invoice_code }}. "
        "The invoice is due by {{ due_date }}.\n"
        "\n"
        "Please don’t hesitate to get in touch if you have any questions, "
        "or would like to clarify anything.\n"
        "\n"
        "{{ signature }}"
    ),
    "reminder_subject": REMINDER_SUBJECT,
    "reminder_message": _(
        "Dear {{ first_name }} {{ last_name }},\n"
        "\n"
        "I hope you are well. This is just to remind you that payment on invoice "
        "{{ invoice_code }}, which was sent on {{ sent_date }}, hasn't been received yet. "
        "Please find the invoice attached.\n"
        "\n"
        "If the payment has already been sent, please disregard this notice.\n"
        "\n"
        "Please don’t hesitate to get in touch if you have any questions, "
        "or would like to clarify anything.\n"
        "\n"
        "{{ signature }}"
    ),
}

INFORMAL = {
    "name": _("Informal"),
    "is_default": False,
    "invoice_subject": INVOICE_SUBJECT,
    "invoice_message": _(
        "Hi {{ first_name }},\n"
        "\n"
        "I hope you are well. Please find attached invoice {{ invoice_code }}. "
        "It is due by {{ due_date }}.\n"
        "\n"
        "Don’t hesitate to get in touch if you have any questions, "
        "or would like to clarify anything.\n"
        "\n"
        "{{ signature }}"
    ),
    "reminder_subject": REMINDER_SUBJECT,
    "reminder_message": _(
        "Hi {{ first_name }},\n"
        "\n"
        "I hope you are well. Just a reminder that payment on invoice {{ invoice_code }}, "
        "sent on {{ sent_date }}, hasn't been received yet. Please find the invoice attached.\n"
        "\n"
        "If the payment has already been sent, please disregard this message.\n"
        "\n"
        "Don’t hesitate to get in touch if you have any questions, "
        "or would like to clarify anything.\n"
        "\n"
        "{{ signature }}"
    ),
}

DEFAULT_EMAIL_TEXTS = (FORMAL, INFORMAL)


def create_default_email_templates(company, email_template_model=None):
    """Create the default texts of a company, in every UI language.

    `email_template_model` lets data migrations pass their historical model."""
    if email_template_model is None:
        from .models import EmailTemplate as email_template_model
    templates = []
    for language, _name in settings.LANGUAGES:
        with translation.override(language):
            for text in DEFAULT_EMAIL_TEXTS:
                templates.append(
                    email_template_model(
                        company=company,
                        language=language,
                        **{
                            key: value if isinstance(value, bool) else str(value)
                            for key, value in text.items()
                        },
                    )
                )
    return email_template_model.objects.bulk_create(templates)
