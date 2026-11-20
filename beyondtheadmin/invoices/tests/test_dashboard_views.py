from unittest.mock import patch

from django.core.exceptions import PermissionDenied
from django.http import Http404
from django.test import TestCase
from django.test.client import RequestFactory
from django.urls import reverse

from beyondtheadmin.clients.tests.factories import ClientFactory
from beyondtheadmin.companies.tests.factories import CompanyFactory
from beyondtheadmin.users.tests.factories import UserFactory

from ..models import Invoice
from ..views.dashboard import InvoiceCreateView, InvoiceUpdateView
from .factories import InvoiceFactory


class InvoiceCreateViewTests(TestCase):
    def setUp(self) -> None:
        self.factory = RequestFactory()
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.client = ClientFactory(company=self.company)
        self.user.companies.add(self.company)
        self.url = reverse("invoices:create")
        self.request = self._get_request(self.url)
        self.request.user = self.user
        self.view = InvoiceCreateView.as_view()

    def _get_request(self, url):
        request = self.factory.get(url)
        request.user = self.user
        return request

    def test_access_forbidden_without_company(self):
        self.user.companies.clear()
        with self.assertRaises(PermissionDenied):
            self.view(self.request)

    def test_company_query_param_adds_context(self):
        request = self._get_request(self.url + f"?company={self.company.id}")
        response = self.view(request)
        self.assertIn("company", response.context_data)
        self.assertEqual(response.context_data["company"], self.company.id)

    def test_company_query_param_raises_permission_denied(self):
        company = CompanyFactory()
        request = self._get_request(self.url + f"?company={company.id}")
        with self.assertRaises(PermissionDenied):
            self.view(request)

    def test_client_query_param_adds_context(self):
        request = self._get_request(self.url + f"?client={self.client.id}")
        response = self.view(request)
        self.assertIn("client", response.context_data)
        self.assertEqual(response.context_data["client"], self.client.id)

    def test_client_query_param_raises_permission_denied(self):
        client = ClientFactory()
        request = self._get_request(self.url + f"?client={client.id}")
        with self.assertRaises(PermissionDenied):
            self.view(request)


class InvoiceUpdateViewTests(TestCase):
    def setUp(self) -> None:
        self.factory = RequestFactory()
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.client = ClientFactory(company=self.company)
        self.invoice = InvoiceFactory(company=self.company, client=self.client)
        self.user.companies.add(self.company)
        self.url = reverse("invoices:update", kwargs={"pk": self.invoice.id})
        self.request = self._get_request(self.url)
        self.request.user = self.user
        self.view = InvoiceUpdateView.as_view()

    def _get_request(self, url):
        request = self.factory.get(url)
        request.user = self.user
        return request

    def raise_404_if_not_draft(self):
        self.invoice.set_sent()
        with self.assertRaises(Http404):
            self.view(self.request, pk=self.invoice.id)

    def test_access_forbidden_without_company(self):
        self.user.companies.clear()
        with self.assertRaises(PermissionDenied):
            self.view(self.request, pk=self.invoice.id)

    def test_access_forbidden(self):
        self.invoice.company = CompanyFactory()
        self.invoice.created_by = UserFactory()
        self.invoice.save()
        with self.assertRaises(Http404):
            self.view(self.request, pk=self.invoice.id)

    def test_client_return_selects_a_client_of_the_same_company(self):
        client = ClientFactory(company=self.company)
        request = self._get_request(self.url + f"?client={client.pk}")
        response = self.view(request, pk=self.invoice.pk)
        self.assertEqual(response.context_data["client"], client.pk)

    def test_client_return_cannot_select_another_companys_client(self):
        client = ClientFactory()
        self.user.companies.add(client.company)
        request = self._get_request(self.url + f"?client={client.pk}")
        with self.assertRaises(Http404):
            self.view(request, pk=self.invoice.pk)

    def test_invoice_in_context(self):
        response = self.view(self.request, pk=self.invoice.id)
        self.assertEqual(response.status_code, 200)
        self.assertIn("invoice", response.context_data)
        self.assertEqual(response.context_data["invoice"], self.invoice)


class InvoiceSendMailViewTests(TestCase):
    def setUp(self) -> None:
        self.user = UserFactory()
        self.invoice = InvoiceFactory()
        self.user.companies.add(self.invoice.company)
        self.client.force_login(self.user)

    def _post(self, url_name):
        url = reverse(url_name, kwargs={"pk": self.invoice.pk})
        with self.captureOnCommitCallbacks(execute=True):
            self.response = self.client.post(url, {"subject": "Invoice", "message": "Hello"})
        self.invoice.refresh_from_db()

    @patch("beyondtheadmin.invoices.views.dashboard.send_invoice_email")
    def test_invoice_is_marked_sent_right_away(self, send_invoice_email):
        self._post("invoices:send")

        self.assertRedirects(
            self.response, self.invoice.company.detail_url, fetch_redirect_response=False
        )
        self.assertEqual(self.invoice.status, Invoice.STATUS.sent)
        self.assertIsNotNone(self.invoice.sent_date)
        self.assertIsNone(self.invoice.email_sent_date)
        send_invoice_email.delay.assert_called_once_with(
            self.invoice.pk, "Invoice", "Hello\n\n", reminder=False
        )

    @patch("beyondtheadmin.invoices.views.dashboard.send_invoice_email")
    def test_reminder_keeps_sent_date(self, send_invoice_email):
        self.invoice.set_sent()
        sent_date = self.invoice.sent_date

        self._post("invoices:reminder")

        self.assertEqual(self.invoice.sent_date, sent_date)
        send_invoice_email.delay.assert_called_once_with(
            self.invoice.pk, "Invoice", "Hello\n\n", reminder=True
        )
