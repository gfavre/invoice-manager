from datetime import date, timedelta

from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.test import TestCase
from django.test.client import RequestFactory
from django.urls import reverse

from beyondtheadmin.companies.tests.factories import CompanyFactory
from beyondtheadmin.invoices.models import Invoice
from beyondtheadmin.invoices.tests.factories import InvoiceFactory
from beyondtheadmin.users.tests.factories import UserFactory

from ..views.dashboard import ClientAppView
from .factories import ClientFactory


class ClientAppViewTests(TestCase):
    def setUp(self) -> None:
        self.factory = RequestFactory()
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.client = ClientFactory(company=self.company)
        self.user.companies.add(self.company)
        self.url = reverse("clients:update", kwargs={"pk": self.client.id})
        self.request = self._get_request(self.url)
        self.request.user = self.user
        self.view = ClientAppView.as_view()

    def _get_request(self, url):
        request = self.factory.get(url)
        request.user = self.user
        return request

    def test_access_forbidden_without_company(self):
        self.user.companies.clear()
        with self.assertRaises(PermissionDenied):
            self.view(self.request)

    def test_client_not_belonging_to_user_raise_404(self):
        with self.assertRaises(Http404):
            self.view(self.request, pk=ClientFactory().id)

    def test_create(self):
        url = reverse("clients:create")
        request = self._get_request(url)
        response = self.view(request)
        self.assertEqual(response.status_code, 200)

    def test_company_is_preselected_when_creating_a_client_from_an_invoice(self):
        url = reverse("clients:create") + f"?company={self.company.pk}&invoice=new"
        response = self.view(self._get_request(url))
        self.assertEqual(response.context_data["company_id"], self.company.pk)

    def test_cannot_preselect_another_users_company(self):
        company = CompanyFactory()
        url = reverse("clients:create") + f"?company={company.pk}&invoice=new"
        with self.assertRaises(Http404):
            self.view(self._get_request(url))

    def test_existing_invoice_preselects_its_company(self):
        invoice = InvoiceFactory(company=self.company, client=self.client)
        url = reverse("clients:create") + f"?invoice={invoice.pk}"
        response = self.view(self._get_request(url))
        self.assertEqual(response.context_data["company_id"], self.company.pk)
        self.assertEqual(response.context_data["success_url"], invoice.get_edit_url())

    def test_update(self):
        response = self.view(self.request)
        self.assertEqual(response.status_code, 200)


class ClientListViewTests(TestCase):
    def setUp(self) -> None:
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.user.companies.add(self.company)
        self.client.force_login(self.user)
        self.url = reverse("clients:list")

    def _client_list(self):
        response = self.client.get(self.url)
        self.assertEqual(response.status_code, 200)
        return response, {client.pk: client for client in response.context["client_list"]}

    def test_lists_only_the_users_clients(self):
        own = ClientFactory(company=self.company)
        ClientFactory()

        _response, clients = self._client_list()

        self.assertEqual(list(clients), [own.pk])

    def test_open_amount_last_invoice_and_overdue_count(self):
        client = ClientFactory(company=self.company)
        today = date.today()
        overdue = InvoiceFactory(
            company=self.company,
            client=client,
            status=Invoice.STATUS.sent,
            due_date=today - timedelta(days=3),
            displayed_date=today - timedelta(days=40),
        )
        on_time = InvoiceFactory(
            company=self.company,
            client=client,
            status=Invoice.STATUS.sent,
            due_date=today + timedelta(days=10),
            displayed_date=today - timedelta(days=5),
        )
        InvoiceFactory(
            company=self.company,
            client=client,
            status=Invoice.STATUS.paid,
            displayed_date=today - timedelta(days=60),
        )
        # a canceled invoice is not the last invoice
        InvoiceFactory(
            company=self.company,
            client=client,
            status=Invoice.STATUS.canceled,
            displayed_date=today,
        )
        overdue.refresh_from_db()
        on_time.refresh_from_db()

        _response, clients = self._client_list()

        listed = clients[client.pk]
        self.assertEqual(listed.open_total, overdue.total + on_time.total)
        self.assertEqual(listed.overdue_count, 1)
        self.assertEqual(listed.last_invoice, today - timedelta(days=5))

    def test_client_without_invoice(self):
        client = ClientFactory(company=self.company)

        response, clients = self._client_list()

        self.assertIsNone(clients[client.pk].open_total)
        self.assertContains(response, "client-row")

    def test_empty_list_invites_to_add_a_client(self):
        response, _clients = self._client_list()
        self.assertContains(response, 'class="client-empty"')
        self.assertNotContains(response, 'id="client-list"')

    def test_company_column_only_with_several_companies(self):
        ClientFactory(company=self.company)
        response, _clients = self._client_list()
        self.assertNotContains(response, "client-company")

        self.user.companies.add(CompanyFactory())
        response, _clients = self._client_list()
        self.assertContains(response, "client-company")


class NavigationTests(TestCase):
    def setUp(self) -> None:
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.user.companies.add(self.company)
        self.client.force_login(self.user)

    def test_current_section_is_marked(self):
        response = self.client.get(reverse("clients:list"))
        self.assertContains(
            response,
            f'<a class="app-nav-link active" href="{reverse("clients:list")}" aria-current="page">',
            html=False,
        )

    def test_companies_are_listed_and_the_current_one_is_marked(self):
        response = self.client.get(self.company.detail_url)
        self.assertContains(
            response,
            f'<a class="app-nav-link app-nav-company active" href="{self.company.get_absolute_url()}" '
            'aria-current="page">',
        )

    def test_anonymous_pages_render(self):
        self.client.logout()
        response = self.client.get(reverse("account_login"))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "app-nav-company")
