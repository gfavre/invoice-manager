from django.utils.translation import gettext_lazy as _

from rest_framework import serializers

from .models import Client


class ClientSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    dashboard_url = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()

    class Meta:
        model = Client
        fields = (
            "id",
            "client_type",
            "company_name",
            "salutation",
            "contact_first_name",
            "contact_last_name",
            "contact_email",
            "address",
            "zip_code",
            "city",
            "country",
            "language",
            "currency",
            "payment_delay_days",
            "vat_rate",
            "default_hourly_rate",
            "email_template",
            "slug",
            "invoice_current_count",
            "company",
            "url",
            "dashboard_url",
            "name",
        )

    def get_dashboard_url(self, obj: Client):
        return obj.get_absolute_url()

    def get_name(self, obj: Client):
        return obj.name.replace("\n", " / ")

    def get_url(self, obj: Client):
        return obj.api_url

    def validate(self, attrs):
        attrs = super().validate(attrs)
        company = attrs.get("company", getattr(self.instance, "company", None))
        if "email_template" in attrs:
            email_template = attrs["email_template"]
            if email_template and email_template.company_id != getattr(company, "pk", None):
                raise serializers.ValidationError(
                    {"email_template": _("This email text belongs to another company.")}
                )
        elif self.instance and self.instance.email_template_id and company:
            # moved to another company: its texts are not available any more
            if self.instance.email_template.company_id != company.pk:
                attrs["email_template"] = None
        return attrs

    def update(self, instance, validated_data):
        for key, value in validated_data.items():
            setattr(instance, key, value)
        instance.save(update_fields=validated_data.keys())
        return instance


class ClientListSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    dashboard_url = serializers.SerializerMethodField()
    name = serializers.SerializerMethodField()

    class Meta:
        model = Client
        fields = ("id", "name", "slug", "language", "currency", "vat_rate", "url", "dashboard_url")

    def get_name(self, obj: Client):
        return obj.name.replace("\n", " / ")

    def get_url(self, obj: Client):
        return obj.api_url

    def get_dashboard_url(self, obj: Client):
        return obj.dashboard_url
