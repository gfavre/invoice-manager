from datetime import timedelta

from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.utils.timezone import now
from django.utils.translation import override

from beyondtheadmin.companies.tests.factories import CompanyFactory
from beyondtheadmin.dashboard.views import DashboardView
from beyondtheadmin.users.tests.factories import UserFactory

from ..forms import InvoiceStatusForm
from ..models import Invoice
from .factories import InvoiceFactory


class DashboardFollowUpTests(TestCase):
    def test_follow_up_excludes_paid_invoices_and_other_companies(self):
        user = UserFactory()
        company = CompanyFactory()
        user.companies.add(company)
        overdue = InvoiceFactory(
            company=company, status=Invoice.STATUS.sent, due_date=now().date() - timedelta(days=1)
        )
        draft = InvoiceFactory(company=company, status=Invoice.STATUS.draft)
        InvoiceFactory(company=company, status=Invoice.STATUS.paid)
        InvoiceFactory(status=Invoice.STATUS.sent)
        request = RequestFactory().get(reverse("dashboard"))
        request.user = user
        response = DashboardView.as_view()(request)
        companies = response.context_data["companies"]
        self.assertEqual([item.pk for item in companies], [company.pk])
        self.assertEqual(set(companies[0].pending_invoices), {overdue, draft})


class OpenInvoicesChartTests(TestCase):
    """Regression: in its short canvas, Chart.js's legend took all the height and the open
    invoices bar disappeared. The bar is now plain HTML, sized by dashboard.js."""

    def test_open_invoices_bar_is_html(self):
        user = UserFactory()
        company = CompanyFactory()
        user.companies.add(company)
        self.client.force_login(user)

        for url in (reverse("dashboard"), company.detail_url):
            response = self.client.get(url)
            self.assertContains(
                response, f'data-collect data-url="{company.open_invoices_api_url}"'
            )
            self.assertContains(response, 'class="collect-bar-overdue"')
            self.assertNotContains(response, "horizontalBar")


class InvoiceStatusFormTests(TestCase):
    def test_confirmation_names_the_action(self):
        expected_labels = {
            Invoice.STATUS.paid: "Confirm payment received",
            Invoice.STATUS.canceled: "Cancel invoice",
            Invoice.STATUS.sent: "Mark as sent by post",
        }
        with override("en"):
            for status, label in expected_labels.items():
                with self.subTest(status=status):
                    form = InvoiceStatusForm(initial={"status": status})
                    self.assertEqual(str(form.action_label), label)
                    self.assertFalse(form.helper.form_tag)


class ConfirmPaymentPageTests(TestCase):
    def test_amount_is_in_the_client_currency(self):
        # the question used to say "CHF" whatever the client's currency
        user = UserFactory()
        invoice = InvoiceFactory(client__currency="EUR", status=Invoice.STATUS.sent)
        user.companies.add(invoice.company)
        invoice.client.company = invoice.company
        invoice.client.save()
        self.client.force_login(user)

        with override("en"):
            response = self.client.get(invoice.get_set_paid_url())

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "received EUR ")
        self.assertNotContains(response, "received CHF")


class InvoiceWorkspaceTemplateTests(TestCase):
    def setUp(self):
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.user.companies.add(self.company)
        self.client.force_login(self.user)

    def test_general_list_uses_shared_workspace(self):
        response = self.client.get(reverse("invoices:list"))
        self.assertContains(response, 'id="invoice-list"', count=1)
        self.assertContains(response, 'data-url="' + reverse("api:invoice-list") + '"')
        self.assertContains(response, "js/invoice-list.min.js")

    def test_company_page_uses_the_same_workspace_with_scoped_endpoint(self):
        response = self.client.get(self.company.get_absolute_url())
        self.assertContains(response, 'id="invoice-list"', count=1)
        self.assertContains(response, 'data-url="' + self.company.all_invoices_api_url + '"')
        self.assertContains(response, "js/invoice-list.min.js")
