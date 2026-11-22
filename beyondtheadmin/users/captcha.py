"""Cloudflare Turnstile on the sign-up form.

Turnstile was chosen over reCAPTCHA: no tracking cookies, usually no puzzle to solve, free.
The widget posts its token as "cf-turnstile-response"; the server checks it with Cloudflare.
Empty keys (development without keys, tests) turn the captcha off. If Cloudflare cannot be
reached, the sign-up goes on: the e-mail checks, the bot checks and the confirmation e-mail
still stand, and nobody is locked out by somebody else's outage.
"""
import logging

from django.conf import settings

import requests


VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
TOKEN_FIELD = "cf-turnstile-response"
TIMEOUT_SECONDS = 5

logger = logging.getLogger(__name__)


def captcha_enabled():
    return bool(settings.TURNSTILE_SITE_KEY and settings.TURNSTILE_SECRET_KEY)


def captcha_passed(token, remote_ip=None):
    if not captcha_enabled():
        return True
    if not token:
        return False
    data = {"secret": settings.TURNSTILE_SECRET_KEY, "response": token}
    if remote_ip:
        data["remoteip"] = remote_ip
    try:
        response = requests.post(VERIFY_URL, data=data, timeout=TIMEOUT_SECONDS)
        return bool(response.json().get("success"))
    except (requests.exceptions.RequestException, ValueError):
        logger.warning("Turnstile could not be reached, sign-up captcha skipped")
        return True
