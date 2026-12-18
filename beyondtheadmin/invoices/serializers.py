import locale

from django.contrib.humanize.templatetags.humanize import naturalday, naturaltime
from django.utils.translation import gettext as _

from rest_framework import serializers

from beyondtheadmin.clients.serializers import ClientListSerializer

from .models import Invoice, InvoiceLine, InvoicePDF


class InvoiceLineSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()
    id = serializers.UUIDField(required=False)

    class Meta:
        model = InvoiceLine
        fields = (
            "id",
            "description",
            "note",
            "quantity",
            "unit",
            "price_per_unit",
            "total",
            "url",
        )
        extra_kwargs = {
            "quantity": {"coerce_to_string": False},
            "price_per_unit": {"coerce_to_string": False},
        }

    def get_url(self, obj):
        request = self.context["request"]
        return obj.get_api_url(request)


class InvoiceSerializer(serializers.ModelSerializer):
    preview_url = serializers.SerializerMethodField()
    url = serializers.HyperlinkedIdentityField(view_name="api:invoice-detail", lookup_field="pk")
    lines = InvoiceLineSerializer(many=True, required=False)
    code = serializers.CharField(read_only=True)
    year = serializers.SerializerMethodField()

    class Meta:
        model = Invoice
        fields = (
            "id",
            "status",
            "code",
            "company",
            "client",
            "due_date",
            "displayed_date",
            "vat_rate",
            "title",
            "description",
            "period_start",
            "period_end",
            "url",
            "preview_url",
            "total",
            "lines",
            "version",
            "year",
        )

    def create(self, validated_data):
        lines_data = validated_data.pop("lines", [])
        invoice = super().create(validated_data)
        for line_data in lines_data:
            InvoiceLine.objects.create(invoice=invoice, **line_data)
        return invoice

    def update(self, instance, validated_data):
        lines_data = validated_data.pop("lines", [])
        instance = super().update(instance, validated_data)
        for line in instance.lines.all():
            if line.id not in [line_data.get("id") for line_data in lines_data]:
                line.delete()

        for line_data in lines_data:
            line_id = line_data.pop("id", None)
            if line_id:
                try:
                    line = InvoiceLine.objects.get(id=line_id, invoice=instance)
                    line_serializer = InvoiceLineSerializer(line, data=line_data)
                    line_serializer.is_valid(raise_exception=True)
                    line_serializer.save()
                except InvoiceLine.DoesNotExist:
                    continue
            else:
                line_serializer = InvoiceLineSerializer(data=line_data)
                line_serializer.is_valid(raise_exception=True)
                line_serializer.save(invoice=instance)

        return instance

    def get_url(self, obj):
        return obj.get_api_url()

    def get_preview_url(self, obj):
        return obj.get_absolute_url()

    def get_year(self, obj):
        return obj.displayed_date.year if obj.displayed_date else None


# noinspection PyMethodMayBeStatic
class InvoiceListSerializer(serializers.ModelSerializer):
    ACTION_VIEW = "view"
    ACTION_DUPLICATE = "duplicate"
    ACTION_EDIT = "edit"
    ACTION_SEND = "send"
    ACTION_CANCEL = "cancel"
    ACTION_PAID = "paid"
    ACTION_REMINDER = "reminder"
    ACTION_REOPEN = "reopen"

    client = ClientListSerializer()
    url = serializers.HyperlinkedIdentityField(view_name="api:invoice-detail", lookup_field="pk")
    actions = serializers.SerializerMethodField()
    status = serializers.SerializerMethodField()
    due_date = serializers.SerializerMethodField()
    displayed_date = serializers.SerializerMethodField()
    overdue = serializers.SerializerMethodField()
    year = serializers.SerializerMethodField()

    class Meta:
        datatables_always_serialize = ("id", "title")
        model = Invoice
        fields = (
            "id",
            "status",
            "code",
            "company",
            "client",
            "due_date",
            "displayed_date",
            "overdue",
            "vat_rate",
            "title",
            "description",
            "period_start",
            "period_end",
            "url",
            "total",
            "actions",
            "year",
        )

    def get_actions(self, obj):
        actions = [
            {
                "key": self.ACTION_VIEW,
                "url": obj.get_absolute_url(),
                "label": _("View"),
                "icon_class": "bi-file-earmark-text",
            },
            {
                "key": self.ACTION_DUPLICATE,
                "url": obj.get_duplicate_url(),
                "label": _("Duplicate"),
                "icon_class": "bi-files",
            },
        ]
        if obj.is_draft:
            actions += [
                {
                    "key": self.ACTION_EDIT,
                    "url": obj.get_edit_url(),
                    "label": _("Edit"),
                    "icon_class": "bi-pencil",
                },
                {
                    "key": self.ACTION_SEND,
                    "url": obj.get_send_url(),
                    "label": _("Send"),
                    "icon_class": "bi-box-arrow-right",
                },
                {
                    "key": self.ACTION_CANCEL,
                    "url": obj.get_cancel_url(),
                    "label": _("Cancel"),
                    "icon_class": "bi-trash",
                },
            ]
        if obj.is_sent:
            actions += [
                {
                    "key": self.ACTION_PAID,
                    "url": obj.get_set_paid_url(),
                    "label": _("Payment received"),
                    "icon_class": "bi-credit-card",
                },
                {
                    "key": self.ACTION_REOPEN,
                    "url": obj.get_reopen_url(),
                    "label": _("Reopen to correct"),
                    "icon_class": "bi-arrow-counterclockwise",
                },
            ]
        if obj.is_overdue:
            actions += [
                {
                    "key": self.ACTION_REMINDER,
                    "url": obj.get_reminder_url(),
                    "label": _("Send reminder"),
                    "icon_class": "bi-box-arrow-right",
                },
            ]
        return actions

    def get_due_date(self, obj):
        locale.setlocale(locale.LC_ALL, "")
        return {
            "display": naturalday(obj.due_date),
            "natural": naturaltime(obj.due_datetime),
            "timestamp": obj.due_date,
        }

    def get_displayed_date(self, obj):
        locale.setlocale(locale.LC_ALL, "")
        return {
            "display": naturalday(obj.displayed_date),
            "natural": naturaltime(obj.displayed_datetime),
            "timestamp": obj.displayed_date,
        }

    def get_overdue(self, obj):
        return obj.is_overdue

    def get_status(self, obj):
        if obj.is_overdue:
            return {"label": _("Overdue"), "value": "overdue"}
        return {"label": obj.get_status_display(), "value": obj.status}

    def get_url(self, obj):
        return obj.get_api_url()

    def get_year(self, obj):
        return obj.displayed_date.year if obj.displayed_date else None


class InvoicePDFSerializer(serializers.ModelSerializer):
    class Meta:
        model = InvoicePDF
        fields = ("status", "pdf", "version")
