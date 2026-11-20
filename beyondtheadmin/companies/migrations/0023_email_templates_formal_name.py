from django.db import migrations
from django.db.models import Value
from django.db.models.functions import Replace


OLD_NAME = "{{ first_name }} {{ last_name }}"
NEW_NAME = "{{ formal_name }}"
MESSAGE_FIELDS = ("invoice_message", "reminder_message")


def use_formal_name(apps, schema_editor):
    """The formal default texts greeted with the first and last name: use the form of
    address instead, which falls back to the same first and last name when unknown."""
    EmailTemplate = apps.get_model("companies", "EmailTemplate")
    EmailTemplate.objects.update(
        **{field: Replace(field, Value(OLD_NAME), Value(NEW_NAME)) for field in MESSAGE_FIELDS}
    )


class Migration(migrations.Migration):
    dependencies = [
        ("companies", "0022_default_email_templates"),
        ("clients", "0026_client_salutation"),
    ]

    operations = [
        migrations.RunPython(use_formal_name, migrations.RunPython.noop),
    ]
