import datetime

from django.test import TestCase
from django.urls import reverse
from django.utils.timezone import now

from beyondtheadmin.clients.tests.factories import ClientFactory
from beyondtheadmin.companies.tests.factories import CompanyFactory
from beyondtheadmin.users.tests.factories import UserFactory

from ..models import Invoice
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

    def test_general_list_supports_the_same_filters(self):
        params = self._datatables_params(**{"searchPanes[year][0]": "2024"})
        response = self.client.get(reverse("api:invoice-list"), params)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [row["code"] for row in response.json()["data"]], [self.invoice_2024.code]
        )

    def test_reference_column_search_also_finds_invoice_titles(self):
        self.invoice_2024.title = "Special implementation project"
        self.invoice_2024.save()
        params = self._datatables_params(
            **{"columns[0][name]": "code,title", "search[value]": "Special implementation"}
        )
        response = self.client.get(reverse("api:invoice-list"), params)
        self.assertEqual(
            [row["code"] for row in response.json()["data"]], [self.invoice_2024.code]
        )

    def test_general_filter_options_do_not_include_other_users_clients(self):
        other = InvoiceFactory()
        response = self.client.get(reverse("api:invoice-list"), self._datatables_params())
        options = response.json()["searchPanes"]["options"]["client"]
        self.assertNotIn(str(other.client_id), [option["value"] for option in options])
        self.assertEqual(response.json()["recordsTotal"], 2)

    def test_multiple_years_can_be_selected_together(self):
        params = self._datatables_params(
            **{"searchPanes[year][0]": "2023", "searchPanes[year][1]": "2024"}
        )
        response = self.client.get(self.url, params)
        self.assertEqual(response.json()["recordsFiltered"], 2)

    def test_multiple_clients_can_be_selected_together(self):
        other_client = ClientFactory(company=self.company)
        other_invoice = InvoiceFactory(company=self.company, client=other_client)
        params = self._datatables_params(
            **{
                "searchPanes[client][0]": str(self.invoice_2023.client_id),
                "searchPanes[client][1]": str(other_client.pk),
            }
        )
        response = self.client.get(self.url, params)
        self.assertEqual(response.json()["recordsFiltered"], 3)
        self.assertIn(other_invoice.code, [row["code"] for row in response.json()["data"]])

    def test_overdue_filter_excludes_drafts_and_future_invoices(self):
        self.invoice_2024.status = Invoice.STATUS.sent
        self.invoice_2024.due_date = now().date() - datetime.timedelta(days=1)
        self.invoice_2024.save()
        params = self._datatables_params(**{"searchPanes[overdue][0]": "overdue"})
        response = self.client.get(self.url, params)
        self.assertEqual(
            [row["code"] for row in response.json()["data"]], [self.invoice_2024.code]
        )

    def test_reference_includes_title_and_stable_action_keys(self):
        response = self.client.get(self.url, self._datatables_params())
        invoice = response.json()["data"][0]
        self.assertIn("id", invoice)
        self.assertIn("title", invoice)
        # The actual table requests actions explicitly; include it here as well.
        params = self._datatables_params()
        index = len(COLUMNS)
        params[f"columns[{index}][data]"] = "actions"
        params[f"columns[{index}][searchable]"] = "false"
        params[f"columns[{index}][orderable]"] = "false"
        response = self.client.get(self.url, params)
        self.assertTrue(all("key" in action for action in response.json()["data"][0]["actions"]))
