from decimal import Decimal

from django.conf import settings
from django.db import models, transaction
from django.template import Context, Engine, TemplateDoesNotExist, TemplateSyntaxError
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from ckeditor.fields import RichTextField
from colorfield.fields import ColorField
from django_countries.fields import CountryField
from localflavor.generic.models import BICField, IBANField
from model_utils import Choices
from model_utils.models import TimeStampedModel
from phonenumber_field.modelfields import PhoneNumberField

from beyondtheadmin.utils.model_utils import CLIENT_LANGUAGES, VAT_RATE, UUIDModel


STATUS = Choices(
    ("active", _("Active")),
    ("inactive", _("Inactive")),
)


class ActiveCompanyManager(models.Manager):
    def get_queryset(self):
        return super().get_queryset().filter(status=STATUS.active)


class Company(UUIDModel):
    name = models.CharField(_("Company name"), max_length=255)
    address = models.TextField(_("Address"), blank=True)
    zip_code = models.CharField(_("Postal code"), max_length=10, blank=True)
    city = models.CharField(_("City"), max_length=255, blank=True)
    country = CountryField(_("Country"), blank=True, null=True)

    phone = PhoneNumberField(_("Phone number"), blank=True)
    additional_phone = PhoneNumberField(_("Additional phone number"), blank=True)

    email = models.EmailField(_("Email"), blank=True)
    website = models.URLField(_("Web site"), blank=True)
    enable_vat = models.BooleanField(_("Enable VAT"), default=True)
    vat_id = models.CharField(_("VAT ID"), blank=True, max_length=20)
    vat_rate = models.DecimalField(
        _("VAT rate"),
        max_digits=6,
        decimal_places=4,
        default=VAT_RATE,
        blank=True,
    )
    default_hourly_rate = models.DecimalField(
        _("Hourly rate"), max_digits=6, decimal_places=2, default=Decimal("0.00")
    )
    payment_delay_days = models.IntegerField(
        _("Payment delay"), help_text=_("Default delay in days to due date"), default=30
    )

    name_for_bank = models.CharField(_("Bank account's owner name"), max_length=255, blank=True)
    bank = models.TextField(_("Bank"), blank=True)
    bic = BICField(_("BIC"), blank=True)
    iban = IBANField(_("IBAN"), blank=True)
    show_bank_details = models.BooleanField(
        _("Show bank details on invoice"),
        default=True,
        help_text=_(
            "The IBAN is always required for the QR-bill payment slip, but showing the "
            "bank details section in the invoice body itself is optional"
        ),
    )

    logo = models.ImageField(_("Logo"), blank=True, null=True)
    contrast_color = ColorField(_("Contrast color"), default="#3B4451")

    signature_text = models.CharField(_("Signature as text"), max_length=100, blank=True)
    signature_image = models.ImageField(_("Signature as image"), null=True, blank=True)
    email_signature = models.TextField(_("Email signature"), blank=True)
    invoice_note = RichTextField(
        _("Notes"),
        blank=True,
        help_text=_("Displayed between banking details and signature"),
    )

    override_default_from_email = models.BooleanField(
        _("Override default from email"), default=False
    )
    from_email = models.CharField(
        _("From email"),
        max_length=255,
        blank=True,
    )
    bcc_email = models.EmailField(
        _("Copy of invoices"),
        help_text=_("Email address that will receive every sent invoice in bcc"),
        blank=True,
    )
    thanks = models.TextField(
        _("Thanks"),
        blank=True,
        help_text=_(
            "Thanks at bottom of invoice. If set, this will be on every invoice, regardless of language"
        ),
    )
    status = models.CharField(
        _("Status"),
        max_length=20,
        choices=STATUS,
        default=STATUS.active,
    )
    objects = ActiveCompanyManager()
    all_objects = models.Manager()

    class Meta:
        ordering = ("name", "created")
        verbose_name = _("Company")
        verbose_name_plural = _("Companies")

    def __str__(self):
        return self.name

    @property
    def api_url(self):
        return reverse("api:company-detail", kwargs={"pk": self.pk})

    @property
    def all_invoices_api_url(self):
        return reverse("api:company-invoices", kwargs={"company_pk": self.pk})

    @property
    def bank_account_name(self):
        return self.name_for_bank or self.name

    @property
    def is_complete(self):
        """Whether the company has what every invoice needs: the creditor address and the
        IBAN printed on the QR-bill. The wizard lets one stop halfway; this flags it."""
        return bool(self.address and self.zip_code and self.city and self.iban)

    @property
    def create_invoice_url(self):
        return reverse("invoices:create") + f"?company={self.pk}"

    @property
    def delete_url(self):
        return reverse("companies:delete", kwargs={"pk": self.pk})

    @property
    def earnings_api_url(self):
        return reverse("api:earnings-per-company", kwargs={"company_pk": self.pk})

    @property
    def detail_url(self):
        return reverse("companies:detail", kwargs={"pk": self.pk})

    @property
    def create_email_template_url(self):
        return reverse("companies:email-template-create", kwargs={"company_pk": self.pk})

    @property
    def edit_url(self):
        return reverse("companies:update", kwargs={"pk": self.pk})

    @property
    def has_signature(self):
        return bool(self.signature_text or self.signature_image)

    @property
    def invoice_from_email(self):
        if self.override_default_from_email:
            return self.from_email
        return f"{self.name} <{settings.DEFAULT_INVOICE_FROM_EMAIL}>"

    @property
    def open_invoices_api_url(self):
        return reverse("api:open-invoices-per-company", kwargs={"company_pk": self.pk})

    @property
    def single_line_address(self):
        output = []
        if self.address:
            output.append(self.address)
        if self.zip_code:
            output.append(f"{self.zip_code} {self.city}")
        if self.country:
            output.append(self.country.name)
        return ", ".join(output)

    def set_deleted(self):
        self.status = STATUS.inactive
        self.save()

    def open_invoices(self):
        from beyondtheadmin.invoices.models import Invoice

        return Invoice.visible.filter(company=self).select_related("client")

    def latest_open_invoices(self):
        return self.open_invoices().order_by("-due_date")[:5]

    def get_absolute_url(self):
        return self.detail_url


# a bare engine for user-written plain texts: builtin tags and filters only, no template loading
EMAIL_TEMPLATE_ENGINE = Engine(loaders=[])


class EmailTemplate(UUIDModel):
    """A company's text for invoice and reminder emails, assigned to clients
    (formal or informal address, for instance). Texts are rendered with the placeholders
    of `EMAIL_TEMPLATE_PLACEHOLDERS` (`{{ first_name }}`...)."""

    company = models.ForeignKey(
        verbose_name=_("Company"),
        to=Company,
        related_name="email_templates",
        on_delete=models.CASCADE,
    )
    name = models.CharField(_("Name"), max_length=100, help_text=_("To recognise the text"))
    language = models.CharField(
        _("Language"),
        max_length=2,
        choices=CLIENT_LANGUAGES,
        help_text=_("Language the text is written in"),
    )
    is_default = models.BooleanField(
        _("Default text"),
        default=False,
        help_text=_("Used for clients of this language who have no text assigned"),
    )
    invoice_subject = models.CharField(_("Invoice email subject"), max_length=255)
    invoice_message = models.TextField(_("Invoice email message"))
    reminder_subject = models.CharField(_("Reminder email subject"), max_length=255)
    reminder_message = models.TextField(_("Reminder email message"))

    DUPLICATE_PARAM = "from"

    class Meta:
        ordering = ("language", "name")
        verbose_name = _("Email text")
        verbose_name_plural = _("Email texts")

    def __str__(self):
        return f"{self.name} ({self.language})"

    def get_absolute_url(self):
        return self.get_update_url()

    def get_update_url(self):
        return reverse("companies:email-template-update", kwargs={"pk": self.pk})

    def get_delete_url(self):
        return reverse("companies:email-template-delete", kwargs={"pk": self.pk})

    def get_duplicate_url(self):
        return f"{self.company.create_email_template_url}?{self.DUPLICATE_PARAM}={self.pk}"

    @transaction.atomic
    def save(self, *args, **kwargs):
        if self.is_default:
            # a single default text per company and language
            EmailTemplate.objects.filter(
                company_id=self.company_id, language=self.language, is_default=True
            ).exclude(pk=self.pk).update(is_default=False)
        super().save(*args, **kwargs)

    @staticmethod
    def get_context(invoice):
        from beyondtheadmin.invoices.templatetags.switzerland import swiss_date

        language = invoice.client.language
        return {
            EMAIL_TEMPLATE_PLACEHOLDERS.first_name: invoice.client.contact_first_name,
            EMAIL_TEMPLATE_PLACEHOLDERS.last_name: invoice.client.contact_last_name,
            EMAIL_TEMPLATE_PLACEHOLDERS.formal_name: invoice.client.formal_name,
            EMAIL_TEMPLATE_PLACEHOLDERS.invoice_code: invoice.code,
            EMAIL_TEMPLATE_PLACEHOLDERS.due_date: (
                swiss_date(invoice.due_date, language) if invoice.due_date else ""
            ),
            EMAIL_TEMPLATE_PLACEHOLDERS.sent_date: (
                swiss_date(invoice.sent_date, language) if invoice.sent_date else ""
            ),
            EMAIL_TEMPLATE_PLACEHOLDERS.company: invoice.company.name,
            EMAIL_TEMPLATE_PLACEHOLDERS.signature: invoice.company.email_signature,
        }

    @staticmethod
    def render_text(text, context):
        """Render a user-written text. Invalid syntax is returned as is: the user
        reviews the message before sending anyway."""
        try:
            return EMAIL_TEMPLATE_ENGINE.from_string(text).render(
                Context(context, autoescape=False)
            )
        except (TemplateSyntaxError, TemplateDoesNotExist):
            return text

    def render(self, invoice, reminder=False):
        """Return (subject, message) for an invoice or a reminder."""
        context = self.get_context(invoice)
        if reminder:
            subject, message = self.reminder_subject, self.reminder_message
        else:
            subject, message = self.invoice_subject, self.invoice_message
        # a subject is a single line
        subject = " ".join(self.render_text(subject, context).split())
        return subject, self.render_text(message, context)


EMAIL_TEMPLATE_PLACEHOLDERS = Choices(
    ("first_name", _("Contact first name")),
    ("last_name", _("Contact last name")),
    ("formal_name", _("Mr / Ms and last name, or first and last name")),
    ("invoice_code", _("Invoice number")),
    ("due_date", _("Due date")),
    ("sent_date", _("Date the invoice was sent")),
    ("company", _("Company name")),
    ("signature", _("Email signature")),
)


class Bank(TimeStampedModel):
    name = models.CharField(_("Bank name"), max_length=255)
    code = models.IntegerField(_("Code"), null=True)
    swift = models.CharField(_("BIC/Swift"), blank=True, max_length=11)

    address = models.TextField(_("Address"), blank=True)
    zip_code = models.CharField(_("Postal code"), max_length=10, blank=True)
    city = models.CharField(_("City"), max_length=255, blank=True)
    country = CountryField(_("Country"), blank=True, null=True)

    class Meta:
        ordering = ("name", "created")
        verbose_name = _("Bank")
        verbose_name_plural = _("Banks")

    def __str__(self):
        return self.name
