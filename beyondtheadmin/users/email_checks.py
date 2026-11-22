"""Checks run on the e-mail address of a new account, before the confirmation e-mail is sent.

A confirmation e-mail sent to an address that cannot receive it bounces, and bounces hurt the
reputation of the domain that sends the invoices. So sign-up refuses addresses whose domain
does not receive mail (typos such as "gmial.con", invented domains) and known throwaway
providers. DNS failures never block a sign-up: when in doubt, the address is accepted and
the confirmation e-mail decides.
"""
from functools import lru_cache
from pathlib import Path

from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

import dns.exception
import dns.resolver


DNS_TIMEOUT_SECONDS = 3
DISPOSABLE_DOMAINS_FILE = Path(__file__).parent / "data" / "disposable_domains.txt"
COMMENT_PREFIX = "#"


@lru_cache(maxsize=1)
def disposable_domains():
    lines = DISPOSABLE_DOMAINS_FILE.read_text(encoding="utf-8").splitlines()
    return frozenset(
        line.strip().lower() for line in lines if line.strip() and not line.startswith(COMMENT_PREFIX)
    )


def _has_records(domain, record_type):
    try:
        return bool(dns.resolver.resolve(domain, record_type, lifetime=DNS_TIMEOUT_SECONDS))
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return False


@lru_cache(maxsize=1024)
def domain_receives_mail(domain):
    """MX records, or an address record (mail servers fall back to it when there is no MX)."""
    try:
        return _has_records(domain, "MX") or _has_records(domain, "A") or _has_records(domain, "AAAA")
    except dns.exception.DNSException:
        # timeout, no reachable name server…: do not refuse anybody because of our DNS
        return True


def validate_signup_email(email):
    domain = email.rsplit("@", 1)[-1].strip().lower()
    if domain in disposable_domains():
        raise ValidationError(
            _("Please use a permanent e-mail address: it is the one you will sign in with."),
            code="disposable_email",
        )
    if not domain_receives_mail(domain):
        raise ValidationError(
            _("The domain %(domain)s does not receive e-mail. Check the address for a typo."),
            code="email_domain",
            params={"domain": domain},
        )
