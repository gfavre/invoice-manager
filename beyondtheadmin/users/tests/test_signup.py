import time
from unittest.mock import patch

from django.core.exceptions import ValidationError
from django.test import TestCase

import dns.exception
import dns.resolver
import requests

from ..email_checks import domain_receives_mail, validate_signup_email
from ..forms import SignupForm


STRONG_PASSWORD = "Vacherin-Fribourgeois-2026"


def started_token(seconds_ago):
    form = None
    with patch("django.core.signing.time.time", return_value=time.time() - seconds_ago):
        form = SignupForm()
    return form.initial["form_started"]


class EmailChecksTests(TestCase):
    def setUp(self):
        domain_receives_mail.cache_clear()

    def test_throwaway_provider_is_refused(self):
        with self.assertRaises(ValidationError) as caught:
            validate_signup_email("someone@yopmail.com")
        self.assertEqual(caught.exception.code, "disposable_email")

    @patch("beyondtheadmin.users.email_checks.dns.resolver.resolve", side_effect=dns.resolver.NXDOMAIN)
    def test_domain_that_does_not_exist_is_refused(self, resolve):
        with self.assertRaises(ValidationError) as caught:
            validate_signup_email("someone@gmial.con")
        self.assertEqual(caught.exception.code, "email_domain")

    @patch("beyondtheadmin.users.email_checks.dns.resolver.resolve", return_value=["mx.example.ch"])
    def test_domain_with_mail_servers_is_accepted(self, resolve):
        validate_signup_email("someone@example.ch")

    @patch("beyondtheadmin.users.email_checks.dns.resolver.resolve", side_effect=dns.exception.Timeout)
    def test_dns_failure_never_blocks_a_signup(self, resolve):
        validate_signup_email("someone@example.ch")


@patch("beyondtheadmin.users.forms.validate_signup_email")
class SignupBotChecksTests(TestCase):
    def data(self, **overrides):
        data = {
            "first_name": "Nora",
            "last_name": "Keller",
            "email": "nora@example.ch",
            "password1": STRONG_PASSWORD,
            "password2": STRONG_PASSWORD,
            "website": "",
            "form_started": started_token(seconds_ago=30),
        }
        data.update(overrides)
        return data

    def test_a_person_can_sign_up(self, validate):
        form = SignupForm(data=self.data())
        self.assertTrue(form.is_valid(), form.errors)
        validate.assert_called_once_with("nora@example.ch")

    def test_filled_honeypot_is_refused(self, validate):
        self.assertFalse(SignupForm(data=self.data(website="https://spam.example")).is_valid())

    def test_form_posted_at_once_is_refused(self, validate):
        self.assertFalse(SignupForm(data=self.data(form_started=started_token(seconds_ago=0))).is_valid())

    def test_missing_or_forged_start_is_refused(self, validate):
        self.assertFalse(SignupForm(data=self.data(form_started="")).is_valid())
        self.assertFalse(SignupForm(data=self.data(form_started="signup:forged:value")).is_valid())

    def test_page_left_open_for_days_is_refused(self, validate):
        self.assertFalse(
            SignupForm(data=self.data(form_started=started_token(seconds_ago=3 * 24 * 3600))).is_valid()
        )


CAPTCHA_KEYS = {"TURNSTILE_SITE_KEY": "site-key", "TURNSTILE_SECRET_KEY": "secret-key"}


@patch("beyondtheadmin.users.forms.validate_signup_email")
class SignupCaptchaTests(TestCase):
    def data(self, **overrides):
        data = {
            "last_name": "Keller",
            "email": "nora@example.ch",
            "password1": STRONG_PASSWORD,
            "password2": STRONG_PASSWORD,
            "form_started": started_token(seconds_ago=30),
            "cf-turnstile-response": "token-from-the-widget",
        }
        data.update(overrides)
        return data

    def test_off_without_keys(self, validate):
        form = SignupForm(data=self.data(**{"cf-turnstile-response": ""}))
        self.assertTrue(form.is_valid(), form.errors)
        self.assertEqual(form.captcha_site_key, "")

    @patch("beyondtheadmin.users.captcha.requests.post")
    def test_cloudflare_says_human(self, post, validate):
        post.return_value.json.return_value = {"success": True}
        with self.settings(**CAPTCHA_KEYS):
            form = SignupForm(data=self.data())
            self.assertTrue(form.is_valid(), form.errors)
            self.assertEqual(form.captcha_site_key, "site-key")
        self.assertEqual(post.call_args.kwargs["data"]["response"], "token-from-the-widget")

    @patch("beyondtheadmin.users.captcha.requests.post")
    def test_cloudflare_says_robot(self, post, validate):
        post.return_value.json.return_value = {"success": False}
        with self.settings(**CAPTCHA_KEYS):
            self.assertFalse(SignupForm(data=self.data()).is_valid())

    @patch("beyondtheadmin.users.captcha.requests.post")
    def test_missing_token_is_refused_without_asking_cloudflare(self, post, validate):
        with self.settings(**CAPTCHA_KEYS):
            self.assertFalse(SignupForm(data=self.data(**{"cf-turnstile-response": ""})).is_valid())
        post.assert_not_called()

    @patch("beyondtheadmin.users.captcha.requests.post", side_effect=requests.exceptions.ConnectionError)
    def test_cloudflare_unreachable_does_not_lock_people_out(self, post, validate):
        with self.settings(**CAPTCHA_KEYS):
            self.assertTrue(SignupForm(data=self.data()).is_valid())
