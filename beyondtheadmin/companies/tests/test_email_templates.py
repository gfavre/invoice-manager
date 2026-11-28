import datetime
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils.translation import override

from beyondtheadmin.clients.tests.factories import ClientFactory
from beyondtheadmin.invoices.tests.factories import InvoiceFactory, InvoiceLineFactory
from beyondtheadmin.users.tests.factories import UserFactory

from ..models import EmailTemplate
from .factories import CompanyFactory


FR, DE, EN, IT = "fr", "de", "en", "it"


def get_template(company, language, is_default):
    return company.email_templates.get(language=language, is_default=is_default)


class DefaultEmailTemplatesTests(TestCase):
    def test_new_company_gets_formal_and_informal_texts_in_every_language(self):
        company = CompanyFactory()

        for language in (FR, DE, EN):
            self.assertEqual(company.email_templates.filter(language=language).count(), 2)
            # formal address is the default
            self.assertEqual(
                company.email_templates.filter(language=language, is_default=True).count(), 1
            )
        self.assertIn("vous", get_template(company, FR, is_default=True).invoice_message)
        self.assertIn("tu ", get_template(company, FR, is_default=False).invoice_message)
        self.assertEqual(get_template(company, FR, is_default=True).name, "Vouvoiement")
        self.assertEqual(get_template(company, FR, is_default=False).name, "Tutoiement")
        self.assertIn("Ihnen", get_template(company, DE, is_default=True).invoice_message)
        self.assertIn("dir", get_template(company, DE, is_default=False).invoice_message)

    def test_a_single_default_per_language(self):
        company = CompanyFactory()
        informal = get_template(company, FR, is_default=False)

        informal.is_default = True
        informal.save()

        self.assertEqual(get_template(company, FR, is_default=True), informal)
        # other languages are untouched
        self.assertEqual(company.email_templates.filter(is_default=True).count(), 3)


class ClientEmailTemplateTests(TestCase):
    def setUp(self) -> None:
        self.company = CompanyFactory()

    def test_client_without_text_gets_the_default_of_its_language(self):
        client = ClientFactory(company=self.company, language=DE)
        self.assertEqual(client.get_email_template(), get_template(self.company, DE, True))

    def test_client_assigned_text_wins(self):
        informal = get_template(self.company, FR, is_default=False)
        client = ClientFactory(company=self.company, language=FR, email_template=informal)
        self.assertEqual(client.get_email_template(), informal)

    def test_no_text_for_language_falls_back_to_built_in_text(self):
        client = ClientFactory(company=self.company, language=IT)
        self.assertIsNone(client.get_email_template())


class EmailTemplateRenderTests(TestCase):
    def setUp(self) -> None:
        self.company = CompanyFactory(email_signature="-- ACME")
        self.client_obj = ClientFactory(
            company=self.company,
            language=FR,
            contact_first_name="Alice",
            contact_last_name="Martin",
        )
        self.invoice = InvoiceFactory(
            company=self.company,
            client=self.client_obj,
            due_date=datetime.date(2026, 12, 31),
        )

    def test_placeholders_are_replaced(self):
        subject, message = get_template(self.company, FR, is_default=True).render(self.invoice)

        self.assertEqual(subject, f"Facture {self.invoice.code} de {self.company.name}")
        self.assertTrue(message.startswith("Bonjour Alice Martin,"))
        self.assertIn(f"la facture {self.invoice.code}", message)
        self.assertIn("31 décembre 2026", message)
        self.assertTrue(message.endswith("-- ACME"))

    def test_formal_text_uses_the_form_of_address(self):
        self.client_obj.salutation = self.client_obj.SALUTATIONS.ms
        formal = get_template(self.company, FR, is_default=True)

        with override(FR):
            _subject, message = formal.render(self.invoice)
        self.assertTrue(message.startswith("Bonjour Mme Martin,"))

        self.client_obj.language = DE
        with override(DE):
            _subject, message = get_template(self.company, DE, is_default=True).render(
                self.invoice
            )
        self.assertTrue(message.startswith("Guten Tag Frau Martin"))

    def test_form_of_address_without_last_name_falls_back_to_full_name(self):
        self.client_obj.salutation = self.client_obj.SALUTATIONS.mr
        self.client_obj.contact_last_name = ""
        self.assertEqual(self.client_obj.formal_name, "Alice")

    def test_reminder_texts(self):
        subject, message = get_template(self.company, FR, is_default=False).render(
            self.invoice, reminder=True
        )
        self.assertTrue(subject.startswith("Rappel - Facture"))
        self.assertTrue(message.startswith("Cher Alice,"))

    def test_text_is_not_escaped(self):
        self.company.name = "Dupont & Fils"
        email_template = EmailTemplate(
            company=self.company,
            invoice_subject="{{ company }}",
            invoice_message="<{{ company }}>",
        )
        self.assertEqual(email_template.render(self.invoice), ("Dupont & Fils", "<Dupont & Fils>"))

    def test_invalid_or_unsafe_syntax_is_returned_as_is(self):
        for text in ("{% if %}", "{% load static %}", '{% include "base.html" %}'):
            email_template = EmailTemplate(
                company=self.company, invoice_subject="Subject", invoice_message=text
            )
            self.assertEqual(email_template.render(self.invoice)[1], text)


class InvoiceSendWithEmailTemplateTests(TestCase):
    def setUp(self) -> None:
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.user.companies.add(self.company)
        self.client_obj = ClientFactory(
            company=self.company, language=FR, contact_first_name="Alice"
        )
        self.invoice = InvoiceFactory(company=self.company, client=self.client_obj)
        InvoiceLineFactory(invoice=self.invoice)
        self.client.force_login(self.user)

    def _get_initial(self, url_name="invoices:send", **params):
        url = reverse(url_name, kwargs={"pk": self.invoice.pk})
        response = self.client.get(url, params)
        self.assertEqual(response.status_code, 200)
        return response

    def test_client_without_text_gets_formal_default(self):
        response = self._get_initial()
        self.assertTrue(response.context["form"].initial["message"].startswith("Bonjour Alice"))

    def test_client_assigned_text_is_used(self):
        self.client_obj.email_template = get_template(self.company, FR, is_default=False)
        self.client_obj.save()

        response = self._get_initial()

        self.assertIn("tu vas bien", response.context["form"].initial["message"])

    def test_text_can_be_picked_on_the_send_page(self):
        informal = get_template(self.company, FR, is_default=False)
        response = self._get_initial(template=informal.pk)
        self.assertIn("tu vas bien", response.context["form"].initial["message"])

    def test_other_companys_text_cannot_be_picked(self):
        other = get_template(CompanyFactory(), FR, is_default=False)
        response = self._get_initial(template=other.pk)
        self.assertTrue(response.context["form"].initial["message"].startswith("Bonjour Alice"))

    def test_invalid_template_param_is_ignored(self):
        response = self._get_initial(template="not-a-uuid")
        self.assertTrue(response.context["form"].initial["message"].startswith("Bonjour Alice"))

    def test_language_without_text_uses_built_in_text(self):
        self.company.email_templates.all().delete()
        response = self._get_initial()
        self.assertTrue(response.context["form"].initial["message"].startswith("Cher Alice"))

    def test_reminder_uses_reminder_text(self):
        self.invoice.set_sent()
        response = self._get_initial("invoices:reminder")
        self.assertIn("rappeler", response.context["form"].initial["message"])

    def test_confirmation_prompts_follow_the_interface_language(self):
        self.invoice.set_sent()
        for language, invoice_prompt, reminder_prompt in (
            (FR, "Confirmez l’envoi de la facture", "Confirmez l’envoi d’un rappel"),
            (
                DE,
                "Bestätigen Sie den Versand der Rechnung",
                "Bestätigen Sie den Versand einer Mahnung",
            ),
        ):
            with self.subTest(language=language), override(language):
                self.assertContains(self.client.get(self.invoice.get_send_url()), invoice_prompt)
                self.assertContains(
                    self.client.get(self.invoice.get_reminder_url()), reminder_prompt
                )

    def test_reminder_form_posts_to_the_reminder_view(self):
        # regression: the reminder page posted to the invoice send view
        self.invoice.set_sent()
        response = self._get_initial("invoices:reminder")
        self.assertEqual(response.context["form_action_url"], self.invoice.get_reminder_url())
        self.assertContains(response, f'action="{self.invoice.get_reminder_url()}"')

    @patch("beyondtheadmin.invoices.views.dashboard.send_invoice_email")
    def test_reminder_posted_from_the_page_is_sent_as_reminder(self, send_invoice_email):
        self.invoice.set_sent()
        response = self._get_initial("invoices:reminder")
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(response.context["form_action_url"], {"subject": "S", "message": "M"})
        send_invoice_email.delay.assert_called_once_with(
            self.invoice.pk, "S", "M\n\n", reminder=True
        )


class EmailTemplateViewsTests(TestCase):
    def setUp(self) -> None:
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.user.companies.add(self.company)
        self.client.force_login(self.user)
        self.other_template = get_template(CompanyFactory(), FR, is_default=True)

    def _data(self, **extra):
        data = {
            "name": "Formel court",
            "language": FR,
            "invoice_subject": "Facture {{ invoice_code }}",
            "invoice_message": "Bonjour {{ first_name }}",
            "reminder_subject": "Rappel {{ invoice_code }}",
            "reminder_message": "Rappel",
        }
        data.update(extra)
        return data

    def test_company_page_lists_its_texts(self):
        response = self.client.get(self.company.detail_url)
        self.assertContains(response, "Tutoiement")
        self.assertNotContains(response, self.other_template.get_update_url())

    def test_create(self):
        response = self.client.post(self.company.create_email_template_url, self._data())

        self.assertRedirects(response, self.company.detail_url, fetch_redirect_response=False)
        created = self.company.email_templates.get(name="Formel court")
        self.assertFalse(created.is_default)

    def test_cannot_create_for_another_company(self):
        url = self.other_template.company.create_email_template_url
        self.assertEqual(self.client.post(url, self._data()).status_code, 404)

    def test_duplicate_prefills_the_form(self):
        informal = get_template(self.company, FR, is_default=False)
        response = self.client.get(informal.get_duplicate_url())
        self.assertEqual(
            response.context["form"].initial["invoice_message"], informal.invoice_message
        )

    def test_cannot_duplicate_another_companys_text(self):
        url = (
            f"{self.company.create_email_template_url}"
            f"?{EmailTemplate.DUPLICATE_PARAM}={self.other_template.pk}"
        )
        response = self.client.get(url)
        self.assertNotIn("invoice_message", response.context["form"].initial)

    def test_invalid_syntax_is_rejected(self):
        response = self.client.post(
            self.company.create_email_template_url, self._data(invoice_message="{% if %}")
        )
        self.assertEqual(response.status_code, 200)
        self.assertIn("invoice_message", response.context["form"].errors)

    def test_update_and_delete_are_scoped_to_users_companies(self):
        for url in (self.other_template.get_update_url(), self.other_template.get_delete_url()):
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url, self._data()).status_code, 404)
        self.assertTrue(EmailTemplate.objects.filter(pk=self.other_template.pk).exists())

    def test_delete_sends_clients_back_to_the_default_text(self):
        informal = get_template(self.company, FR, is_default=False)
        client = ClientFactory(company=self.company, language=FR, email_template=informal)

        self.client.post(informal.get_delete_url())

        client.refresh_from_db()
        self.assertIsNone(client.email_template)
        self.assertEqual(client.get_email_template(), get_template(self.company, FR, True))


class ClientApiEmailTemplateTests(TestCase):
    def setUp(self) -> None:
        self.user = UserFactory()
        self.company = CompanyFactory()
        self.user.companies.add(self.company)
        self.client_obj = ClientFactory(company=self.company, language=FR)
        self.client.force_login(self.user)

    def _patch(self, data):
        return self.client.patch(self.client_obj.api_url, data, content_type="application/json")

    def test_company_list_exposes_its_texts(self):
        response = self.client.get(reverse("api:company-list"))
        company = response.json()["results"][0]
        self.assertEqual(len(company["email_templates"]), self.company.email_templates.count())

    def test_assign_a_text(self):
        informal = get_template(self.company, FR, is_default=False)
        response = self._patch({"email_template": str(informal.pk)})
        self.assertEqual(response.status_code, 200)
        self.client_obj.refresh_from_db()
        self.assertEqual(self.client_obj.email_template, informal)

    def test_cannot_assign_another_companys_text(self):
        other = get_template(CompanyFactory(), FR, is_default=False)
        response = self._patch({"email_template": str(other.pk)})
        self.assertEqual(response.status_code, 400)
        self.client_obj.refresh_from_db()
        self.assertIsNone(self.client_obj.email_template)

    def test_moving_client_to_another_company_drops_its_text(self):
        self.client_obj.email_template = get_template(self.company, FR, is_default=False)
        self.client_obj.save()
        other_company = CompanyFactory()
        self.user.companies.add(other_company)

        response = self._patch({"company": str(other_company.pk)})

        self.assertEqual(response.status_code, 200)
        self.client_obj.refresh_from_db()
        self.assertIsNone(self.client_obj.email_template)


class FormalNameMigrationTests(TestCase):
    def test_existing_texts_use_the_form_of_address(self):
        from importlib import import_module

        from django.apps import apps

        migration = import_module(
            "beyondtheadmin.companies.migrations.0023_email_templates_formal_name"
        )
        company = CompanyFactory()
        email_template = get_template(company, FR, is_default=True)
        email_template.invoice_message = "Bonjour {{ first_name }} {{ last_name }},"
        email_template.save()

        migration.use_formal_name(apps, None)

        email_template.refresh_from_db()
        self.assertEqual(email_template.invoice_message, "Bonjour {{ formal_name }},")


class CompanyPageEmailTemplatesOrderTests(TestCase):
    def test_texts_are_ordered_by_language_default_first(self):
        # regression: Meta.ordering is ignored by the clients count aggregation
        user = UserFactory()
        company = CompanyFactory()
        user.companies.add(company)
        self.client.force_login(user)

        response = self.client.get(company.detail_url)

        listed = [(t.language, t.is_default) for t in response.context["email_templates"]]
        self.assertEqual(listed, sorted(listed, key=lambda item: (item[0], not item[1])))
