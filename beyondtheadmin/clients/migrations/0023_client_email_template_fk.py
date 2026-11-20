from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ("companies", "0022_default_email_templates"),
        ("clients", "0022_alter_client_company_name"),
    ]

    operations = [
        migrations.RenameField(
            model_name="client",
            old_name="email_template",
            new_name="legacy_email_template",
        ),
        migrations.AddField(
            model_name="client",
            name="email_template",
            field=models.ForeignKey(
                blank=True,
                help_text="Text of invoice and reminder emails. Empty: the default text of its language",
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name="clients",
                to="companies.emailtemplate",
                verbose_name="Email text",
            ),
        ),
    ]
