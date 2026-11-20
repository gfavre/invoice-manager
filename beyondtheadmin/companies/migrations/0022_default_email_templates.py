from django.db import migrations

from beyondtheadmin.companies.email_texts import create_default_email_templates


def create_defaults(apps, schema_editor):
    Company = apps.get_model("companies", "Company")
    EmailTemplate = apps.get_model("companies", "EmailTemplate")
    for company in Company.objects.exclude(email_templates__isnull=False):
        create_default_email_templates(company, EmailTemplate)


class Migration(migrations.Migration):

    dependencies = [
        ("companies", "0021_emailtemplate"),
    ]

    operations = [
        migrations.RunPython(create_defaults, migrations.RunPython.noop),
    ]
