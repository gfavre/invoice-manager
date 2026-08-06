from unittest.mock import patch

from django.contrib import admin
from django.contrib.messages.storage.fallback import FallbackStorage
from django.test import RequestFactory, TestCase

from beyondtheadmin.users.tests.factories import UserFactory

from ..admin import InvoiceAdmin
from ..models import Invoice
from .factories import InvoiceFactory


class RegeneratePdfsActionTests(TestCase):
    def setUp(self):
        self.invoice_admin = InvoiceAdmin(Invoice, admin.site)
        self.factory = RequestFactory()
        self.user = UserFactory(email="staff@example.com")

    def _request(self):
        request = self.factory.post("/admin/invoices/invoice/")
        request.user = self.user
        request.session = {}
        request._messages = FallbackStorage(request)
        return request

    @patch("beyondtheadmin.invoices.admin.regenerate_invoice_pdfs_task")
    def test_dispatches_task_with_selected_invoice_ids_and_requesting_users_email(self, mock_task):
        invoice1 = InvoiceFactory()
        invoice2 = InvoiceFactory()
        queryset = Invoice.objects.filter(id__in=[invoice1.id, invoice2.id])

        self.invoice_admin.regenerate_pdfs(self._request(), queryset)

        mock_task.delay.assert_called_once()
        called_ids, called_email = mock_task.delay.call_args[0]
        self.assertCountEqual(called_ids, [invoice1.id, invoice2.id])
        self.assertEqual(called_email, self.user.email)

    @patch("beyondtheadmin.invoices.admin.regenerate_invoice_pdfs_task")
    def test_does_not_run_regeneration_synchronously(self, mock_task):
        # Only .delay() (async) should be called - never the task function directly,
        # which is exactly the synchronous behaviour that risks timing out.
        invoice = InvoiceFactory()
        queryset = Invoice.objects.filter(id=invoice.id)

        self.invoice_admin.regenerate_pdfs(self._request(), queryset)

        mock_task.assert_not_called()
        mock_task.delay.assert_called_once()
