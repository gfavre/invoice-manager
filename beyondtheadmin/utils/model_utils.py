import uuid
from decimal import Decimal

from django.db import models

from model_utils.models import TimeStampedModel


VAT_RATE = Decimal("0.081")


class UUIDModel(TimeStampedModel):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    class Meta:
        abstract = True
