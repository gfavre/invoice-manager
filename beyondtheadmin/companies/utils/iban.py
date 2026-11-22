from django.core.exceptions import ValidationError

import requests
from localflavor.generic.validators import IBANValidator

from ..models import Bank
from ..serializers import BankSerializer


class OpenIban:
    URL = "https://openiban.com/validate/{iban}?getBIC=true&validateBankCode=true"
    TIMEOUT_SECONDS = 5

    @staticmethod
    def validate_iban(iban):
        """The checksum is verified locally, so a wrong IBAN is always reported as invalid;
        openiban.com is only asked for the bank, and its failures leave the bank unknown."""
        iban = "".join(iban.split()).upper()
        try:
            IBANValidator()(iban)
        except ValidationError:
            return {"valid": False, "iban": iban, "bank": None}

        bank_data = None
        try:
            response = requests.get(
                url=OpenIban.URL.format(iban=iban), timeout=OpenIban.TIMEOUT_SECONDS
            )
            response_json = response.json()
        except (requests.exceptions.RequestException, ValueError):
            response_json = {}
        bank_code = response_json.get("bankData", {}).get("bankCode", "")
        try:
            bank = Bank.objects.get(code=bank_code)
            bank_data = BankSerializer(instance=bank).data
        except (Bank.DoesNotExist, ValueError):
            pass

        return {"valid": True, "iban": iban, "bank": bank_data}
