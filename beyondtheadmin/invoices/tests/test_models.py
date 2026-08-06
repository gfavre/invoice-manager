from django.test import TestCase

from beyondtheadmin.clients.tests.factories import ClientFactory
from beyondtheadmin.companies.tests.factories import CompanyFactory

from .factories import InvoiceFactory


class ShouldDisplayBankDetailsTests(TestCase):
    def test_false_without_an_iban(self):
        company = CompanyFactory(iban="", show_bank_details=True)
        invoice = InvoiceFactory(company=company, client=ClientFactory(country="CH"))

        self.assertFalse(invoice.should_display_bank_details)

    def test_true_when_company_setting_is_enabled(self):
        company = CompanyFactory(show_bank_details=True)
        invoice = InvoiceFactory(company=company, client=ClientFactory(country="CH"))

        self.assertTrue(invoice.should_display_bank_details)

    def test_false_when_company_setting_is_disabled_and_client_is_swiss(self):
        company = CompanyFactory(show_bank_details=False)
        invoice = InvoiceFactory(company=company, client=ClientFactory(country="CH"))

        self.assertFalse(invoice.should_display_bank_details)

    def test_true_when_company_setting_is_disabled_but_client_is_foreign(self):
        company = CompanyFactory(show_bank_details=False)
        invoice = InvoiceFactory(company=company, client=ClientFactory(country="FR"))

        self.assertTrue(invoice.should_display_bank_details)


class ClientNeedsBankDetailsTests(TestCase):
    def test_false_for_a_swiss_client(self):
        invoice = InvoiceFactory(client=ClientFactory(country="CH"))

        self.assertFalse(invoice.client_needs_bank_details)

    def test_false_for_a_liechtenstein_client(self):
        # Swiss QR-bill's payment infrastructure also covers Liechtenstein.
        invoice = InvoiceFactory(client=ClientFactory(country="LI"))

        self.assertFalse(invoice.client_needs_bank_details)

    def test_true_for_a_foreign_client(self):
        invoice = InvoiceFactory(client=ClientFactory(country="FR"))

        self.assertTrue(invoice.client_needs_bank_details)

    def test_false_when_client_has_no_country_set(self):
        invoice = InvoiceFactory(client=ClientFactory(country=""))

        self.assertFalse(invoice.client_needs_bank_details)
