from django.test import TestCase
from django.urls import reverse


class ApiDocumentationTests(TestCase):
    def test_openapi_schema_is_served(self):
        response = self.client.get(reverse("api-schema"))

        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Tournoi Football API", response.content)

    def test_swagger_ui_is_served(self):
        response = self.client.get(reverse("api-docs"))

        self.assertEqual(response.status_code, 200)
