from unittest.mock import patch

from django.test import TestCase

import requests

from ..utils.iban import OpenIban


VALID_SWISS_IBAN = "CH93 0076 2011 6238 5295 7"
WRONG_CHECKSUM_IBAN = "CH93 0076 2011 6238 5295 8"


class OpenIbanTests(TestCase):
    @patch("beyondtheadmin.companies.utils.iban.requests.get")
    def test_wrong_checksum_is_invalid_without_asking_openiban(self, get):
        result = OpenIban.validate_iban(WRONG_CHECKSUM_IBAN)

        self.assertIs(result["valid"], False)
        get.assert_not_called()

    @patch("beyondtheadmin.companies.utils.iban.requests.get")
    def test_garbage_is_invalid(self, get):
        self.assertIs(OpenIban.validate_iban("not an iban")["valid"], False)
        get.assert_not_called()

    @patch("beyondtheadmin.companies.utils.iban.requests.get")
    def test_openiban_answering_html_does_not_crash(self, get):
        # openiban.com answers some requests with an HTML error page: .json() raises ValueError
        get.return_value.json.side_effect = ValueError("not JSON")

        result = OpenIban.validate_iban(VALID_SWISS_IBAN)

        self.assertIs(result["valid"], True)
        self.assertIsNone(result["bank"])

    @patch("beyondtheadmin.companies.utils.iban.requests.get")
    def test_openiban_unreachable_keeps_a_valid_iban_valid(self, get):
        get.side_effect = requests.exceptions.ConnectionError()

        result = OpenIban.validate_iban(VALID_SWISS_IBAN)

        self.assertIs(result["valid"], True)
        self.assertEqual(result["iban"], "CH9300762011623852957")
