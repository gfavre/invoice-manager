import datetime

from django import forms
from django.conf import settings
from django.contrib.auth import forms as admin_forms
from django.contrib.auth import get_user_model
from django.core import signing
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

from allauth.account.forms import SignupForm as BaseSignupForm
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Column, Field, Layout, Row

from .captcha import TOKEN_FIELD, captcha_enabled, captcha_passed
from .email_checks import validate_signup_email


User = get_user_model()

# Bots fill every field (honeypot) and post the form at once (timing); people do neither.
HONEYPOT_FIELD = "website"
STARTED_FIELD = "form_started"
STARTED_SALT = "users.signup.started"
MIN_FILL_TIME = datetime.timedelta(seconds=3)
MAX_FILL_TIME = datetime.timedelta(days=1)


class UserChangeForm(admin_forms.UserChangeForm):
    class Meta(admin_forms.UserChangeForm.Meta):
        model = User


class UserCreationForm(admin_forms.UserCreationForm):
    error_message = admin_forms.UserCreationForm.error_messages.update(
        {"duplicate_username": _("This username has already been taken.")}
    )

    class Meta(admin_forms.UserCreationForm.Meta):
        model = User

    def clean_username(self):
        username = self.cleaned_data["username"]

        try:
            User.objects.get(username=username)
        except User.DoesNotExist:
            return username

        raise ValidationError(self.error_messages["duplicate_username"])


class SignupForm(BaseSignupForm):
    first_name = forms.CharField(max_length=255, label=_("First name"), required=False)
    last_name = forms.CharField(max_length=255, label=_("Last name"))
    # hidden from people (CSS and assistive technologies), filled in by bots
    website = forms.CharField(
        required=False,
        label=_("Leave this field empty"),
        widget=forms.TextInput(attrs={"autocomplete": "off", "tabindex": "-1"}),
    )
    form_started = forms.CharField(required=False, widget=forms.HiddenInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if not self.is_bound:
            self.initial[STARTED_FIELD] = signing.TimestampSigner(salt=STARTED_SALT).sign("signup")
        self.fields["email"].help_text = _("We will send a link to this address to confirm it.")
        self.helper = FormHelper()
        self.helper.include_media = False
        self.helper.form_tag = False
        self.helper.layout = Layout(
            Row(
                Column("first_name", css_class="form-group col-sm-6 mb-0"),
                Column("last_name", css_class="form-group col-sm-6 mb-0"),
                css_class="form-row",
            ),
            "email",
            "password1",
            "password2",
            Field(HONEYPOT_FIELD, wrapper_class="signup-hp", aria_hidden="true"),
            STARTED_FIELD,
        )

    def clean_email(self):
        email = super().clean_email()
        validate_signup_email(email)
        return email

    def clean(self):
        cleaned_data = super().clean()
        if cleaned_data.get(HONEYPOT_FIELD) or not self._filled_by_a_person():
            raise ValidationError(
                _("The sign-up could not be completed. Please try again."), code="bot"
            )
        if not captcha_passed(self.data.get(TOKEN_FIELD)):
            raise ValidationError(_("Please confirm that you are not a robot."), code="captcha")
        return cleaned_data

    @property
    def captcha_site_key(self):
        """For the template: the Turnstile widget is shown only when the captcha is on."""
        return settings.TURNSTILE_SITE_KEY if captcha_enabled() else ""

    def _filled_by_a_person(self):
        signer = signing.TimestampSigner(salt=STARTED_SALT)
        started = self.cleaned_data.get(STARTED_FIELD, "")
        try:
            signer.unsign(started, max_age=MAX_FILL_TIME)
        except signing.BadSignature:  # forged, missing, or a page left open for days
            return False
        try:
            signer.unsign(started, max_age=MIN_FILL_TIME)
        except signing.SignatureExpired:
            return True  # took longer than a bot would
        return False

    def save(self, request):
        user = super().save(request)
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.save()
        return user
