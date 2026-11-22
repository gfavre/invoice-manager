from django.test import TestCase
from django.urls import reverse

from beyondtheadmin.users.tests.factories import UserFactory

from .factories import CompanyFactory


VALID_SWISS_IBAN = "CH9300762011623852957"


class CompanyCompletenessTests(TestCase):
    def test_complete_with_address_and_iban(self):
        self.assertTrue(CompanyFactory(iban=VALID_SWISS_IBAN).is_complete)

    def test_incomplete_without_iban(self):
        self.assertFalse(CompanyFactory(iban="").is_complete)

    def test_incomplete_without_address(self):
        for field in ("address", "zip_code", "city"):
            with self.subTest(field=field):
                company = CompanyFactory(iban=VALID_SWISS_IBAN, **{field: ""})
                self.assertFalse(company.is_complete)

    def test_dashboard_flags_an_incomplete_company(self):
        user = UserFactory()
        company = CompanyFactory(iban="")
        company.users.add(user)
        self.client.force_login(user)

        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, company.edit_url)
        self.assertContains(response, 'class="company-incomplete"')
