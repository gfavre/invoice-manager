from datetime import timedelta

from django.test import SimpleTestCase
from django.utils.timezone import now
from django.utils.translation import override

from ..templatetags.dates import age, relative


class DateFiltersTests(SimpleTestCase):
    def setUp(self) -> None:
        self.today = now().date()

    def test_age_is_rough_and_only_for_the_past(self):
        with override("en"):
            self.assertEqual(age(self.today - timedelta(days=17)), "2\xa0weeks ago")
            self.assertEqual(age(self.today), "")
            self.assertEqual(age(self.today + timedelta(days=3)), "")
            self.assertEqual(age(None), "")

    def test_relative_in_both_directions(self):
        with override("en"):
            self.assertEqual(relative(self.today), "today")
            self.assertEqual(relative(self.today - timedelta(days=3)), "3\xa0days ago")
            self.assertEqual(relative(self.today + timedelta(days=10)), "in 1\xa0week")
        with override("fr"):
            self.assertEqual(relative(self.today + timedelta(days=2)), "dans 2\xa0jours")
