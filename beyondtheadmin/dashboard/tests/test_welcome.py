from django.test import TestCase
from django.urls import reverse

from beyondtheadmin.users.tests.factories import UserFactory


class WelcomeTests(TestCase):
    def test_a_new_user_is_sent_to_the_company_wizard(self):
        # the dashboard used to embed a form posting to the wizard's page, which only accepts GET (405)
        self.client.force_login(UserFactory())

        response = self.client.get(reverse("dashboard"))

        self.assertContains(response, f'href="{reverse("companies:create")}"')
        self.assertNotContains(response, f'action="{reverse("companies:create")}"')
