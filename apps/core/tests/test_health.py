from unittest import mock

from django.db import OperationalError
from django.test import TestCase, override_settings
from django.urls import reverse


@override_settings(ELASTICSEARCH_URL="")
class HealthCheckTests(TestCase):
    url = reverse("core:health")

    def test_returns_ok_when_database_answers(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"status": "ok", "database": "ok", "search": "disabled"})

    def test_reports_search_without_failing_on_it(self):
        with mock.patch("apps.core.views.etat_recherche", return_value="unreachable"):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["search"], "unreachable")

    def test_returns_503_when_database_is_unreachable(self):
        with (
            mock.patch("apps.core.views.connection.cursor", side_effect=OperationalError),
            self.assertLogs("apps.core.views", level="ERROR"),
        ):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json(), {"status": "error", "database": "unreachable"})

    def test_is_never_cached(self):
        response = self.client.get(self.url)

        self.assertIn("no-cache", response["Cache-Control"])

    def test_rejects_other_methods(self):
        response = self.client.post(self.url)

        self.assertEqual(response.status_code, 405)
