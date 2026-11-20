from django import template
from django.utils.timesince import timesince
from django.utils.timezone import now
from django.utils.translation import gettext as _


register = template.Library()


@register.filter
def age(value):
    """How long ago a date was, roughly ("3 weeks ago"); empty for today and future dates."""
    if not value or value >= now().date():
        return ""
    return _("%(age)s ago") % {"age": timesince(value, depth=1)}
