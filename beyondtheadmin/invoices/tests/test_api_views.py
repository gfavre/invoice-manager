import datetime

from django.test import TestCase
from django.urls import reverse

from beyondtheadmin.clients.tests.factories import ClientFactory
from beyondtheadmin.companies.tests.factories import CompanyFactory
from beyondtheadmin.users.tests.factories import UserFactory

from .factories import InvoiceFactory


COLUMNS = ("code", "client", "displayed_date", "due_date", "overdue", "status", "year")
NOT_SEARCHABLE = ("overdue", "year")
COLUMN_NAMES = {"client": "client.id,client.company_name,client.contact_first_name"}


class CompanyInvoiceListViewTests(TestCase):
    def setUp(self) -> None:
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.user.companies.add(self.company)
        client = ClientFactory(company=self.company)
        self.invoice_2023 = InvoiceFactory(
            company=self.company, client=client, displayed_date=datetime.date(2023, 5, 1)
        )
        self.invoice_2024 = InvoiceFactory(
            company=self.company, client=client, displayed_date=datetime.date(2024, 5, 1)
        )
        self.url = reverse("api:company-invoices", kwargs={"company_pk": self.company.pk})
        self.client.force_login(self.user)

    def _datatables_params(self, **extra):
        params = {"format": "datatables", "draw": 1, "start": 0, "length": 10}
        for index, column in enumerate(COLUMNS):
            params[f"columns[{index}][data]"] = column
            params[f"columns[{index}][name]"] = COLUMN_NAMES.get(column, "")
            params[f"columns[{index}][searchable]"] = str(column not in NOT_SEARCHABLE).lower()
            params[f"columns[{index}][orderable]"] = "true"
        params.update(extra)
        return params

    def test_global_search_does_not_crash(self):
        response = self.client.get(self.url, self._datatables_params(**{"search[value]": "20"}))
        self.assertEqual(response.status_code, 200)

    def test_year_pane_filters_invoices(self):
        params = self._datatables_params(**{"searchPanes[year][0]": "2024"})
        response = self.client.get(self.url, params)
        self.assertEqual(response.status_code, 200)
        codes = [row["code"] for row in response.json()["data"]]
        self.assertEqual(codes, [self.invoice_2024.code])

    def test_year_pane_options(self):
        response = self.client.get(self.url, self._datatables_params())
        years = [option["value"] for option in response.json()["searchPanes"]["options"]["year"]]
        self.assertEqual(years, [2024, 2023])
