import uuid
from decimal import Decimal

from django.db import models

from model_utils import Choices
from model_utils.models import TimeStampedModel


VAT_RATE = Decimal("0.081")

# languages a client can be invoiced in (a superset of the UI languages)
CLIENT_LANGUAGES = Choices(
    ("en", "English"),
    ("de", "Deutsch"),
    ("fr", "Français"),
    ("it", "Italiano"),
)


class UUIDModel(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True
