from django.db.models.signals import post_save
from django.dispatch import receiver

from .email_texts import create_default_email_templates
from .models import Company


@receiver(post_save, sender=Company, dispatch_uid="company_default_email_templates")
def create_company_email_templates(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        create_default_email_templates(instance)
