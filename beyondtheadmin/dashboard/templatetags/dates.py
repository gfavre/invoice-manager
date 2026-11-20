from django import template
from django.utils.timesince import timesince, timeuntil
from django.utils.timezone import now
from django.utils.translation import gettext as _


register = template.Library()


@register.filter
def age(value):
    """How long ago a date was, roughly ("3 weeks ago"); empty for today and future dates."""
    if not value or value >= now().date():
        return ""
    return _("%(age)s ago") % {"age": timesince(value, depth=1)}


@register.filter
def relative(value):
    """A date relative to today, roughly: "3 weeks ago", "in 2 days" or "today"."""
    if not value:
        return ""
    today = now().date()
    if value == today:
        return _("today")
    if value < today:
        return age(value)
    return _("in %(delay)s") % {"delay": timeuntil(value, today, depth=1)}
