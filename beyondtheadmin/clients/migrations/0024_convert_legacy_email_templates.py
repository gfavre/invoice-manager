from django.db import migrations


def convert_legacy_texts(apps, schema_editor):
    """The former free-text field was never used to send emails: keep any text
    written in it as a template of its own, assigned to the client."""
    Client = apps.get_model("clients", "Client")
    EmailTemplate = apps.get_model("companies", "EmailTemplate")
    for client in Client.objects.exclude(legacy_email_template="").select_related("company"):
        base = (
            EmailTemplate.objects.filter(
                company=client.company, language=client.language, is_default=True
            ).first()
            or EmailTemplate.objects.filter(company=client.company, is_default=True).first()
        )
        client.email_template = EmailTemplate.objects.create(
            company=client.company,
            name=(client.company_name or client.contact_last_name or client.slug)[:100],
            language=client.language,
            invoice_subject=base.invoice_subject if base else "",
            invoice_message=client.legacy_email_template,
            reminder_subject=base.reminder_subject if base else "",
            reminder_message=base.reminder_message if base else "",
        )
        client.save(update_fields=["email_template"])


class Migration(migrations.Migration):

    dependencies = [
        ("clients", "0023_client_email_template_fk"),
    ]

    operations = [
        migrations.RunPython(convert_legacy_texts, migrations.RunPython.noop),
    ]
