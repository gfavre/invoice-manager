from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.test import TestCase
from django.test.client import RequestFactory
from django.urls import reverse

from beyondtheadmin.companies.tests.factories import CompanyFactory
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
