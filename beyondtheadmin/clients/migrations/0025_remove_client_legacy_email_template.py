from decimal import Decimal

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("clients", "0024_convert_legacy_email_templates"),
    ]

    operations = [
        migrations.RemoveField(model_name="client", name="legacy_email_template"),
        migrations.AlterField(
            model_name="client",
            name="vat_rate",
            field=models.DecimalField(
                blank=True,
                decimal_places=4,
                default=Decimal("0.081"),
                max_digits=6,
                verbose_name="VAT rate",
            ),
        ),
    ]
