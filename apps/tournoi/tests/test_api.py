from django.urls import resolve, reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tournoi.api import EquipeViewSet
from apps.tournoi.models import NOM_EQUIPE_DEJA_PRIS, Equipe


class EquipeRoutesTests(APITestCase):
    def test_collection_route(self):
        self.assertEqual(reverse("api:equipe-list"), "/api/equipes/")
        self.assertIs(resolve("/api/equipes/").func.cls, EquipeViewSet)

    def test_item_route(self):
        self.assertEqual(reverse("api:equipe-detail", args=[7]), "/api/equipes/7/")
        self.assertIs(resolve("/api/equipes/7/").func.cls, EquipeViewSet)

    def test_documented_in_the_schema(self):
        response = self.client.get(reverse("api-schema"), {"format": "json"})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn("/api/equipes/", response.json()["paths"])


class EquipeApiTests(APITestCase):
    url = "/api/equipes/"

    def setUp(self):
        self.cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        self.antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")

    def detail(self, equipe):
        return f"{self.url}{equipe.pk}/"

    def test_list_is_paginated_and_sorted_by_name(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["count"], 2)
        self.assertEqual([e["nom"] for e in response.data["results"]], ["Cavigal", "FC Antibes"])

    def test_create(self):
        response = self.client.post(self.url, {"nom": "AS Nice Est", "ville": "Nice"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["nom"], "AS Nice Est")
        self.assertTrue(Equipe.objects.filter(nom="AS Nice Est").exists())

    def test_invalid_data_returns_the_common_error_format(self):
        response = self.client.post(self.url, {"nom": "", "ville": "Nice"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"]["code"], "invalid")
        self.assertIn("nom", response.data["error"]["details"])

    def test_duplicate_name_is_rejected_on_the_name_field(self):
        response = self.client.post(self.url, {"nom": "cavigal", "ville": "Nice"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"]["details"], {"nom": [NOM_EQUIPE_DEJA_PRIS]})
        self.assertEqual(Equipe.objects.count(), 2)

    def test_retrieve(self):
        response = self.client.get(self.detail(self.cavigal))

        self.assertEqual(response.data, {"id": self.cavigal.pk, "nom": "Cavigal", "ville": "Nice"})

    def test_unknown_team_returns_404_in_the_common_format(self):
        response = self.client.get(f"{self.url}999999/")

        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
        self.assertEqual(response.data["error"]["status"], 404)

    def test_update(self):
        response = self.client.put(self.detail(self.cavigal), {"nom": "Cavigal Nice", "ville": "Nice"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.cavigal.refresh_from_db()
        self.assertEqual(self.cavigal.nom, "Cavigal Nice")

    def test_partial_update(self):
        response = self.client.patch(self.detail(self.cavigal), {"ville": "Saint-Laurent-du-Var"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["ville"], "Saint-Laurent-du-Var")

    def test_renaming_to_an_existing_name_is_rejected(self):
        response = self.client.patch(self.detail(self.cavigal), {"nom": "fc antibes"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"]["details"], {"nom": [NOM_EQUIPE_DEJA_PRIS]})

    def test_delete(self):
        response = self.client.delete(self.detail(self.antibes))

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Equipe.objects.filter(pk=self.antibes.pk).exists())

    def test_filter_by_city_ignores_case(self):
        response = self.client.get(self.url, {"ville": "ANTIBES"})

        self.assertEqual([e["nom"] for e in response.data["results"]], ["FC Antibes"])

    def test_search_by_name(self):
        response = self.client.get(self.url, {"search": "cavi"})

        self.assertEqual([e["nom"] for e in response.data["results"]], ["Cavigal"])

    def test_ordering(self):
        response = self.client.get(self.url, {"ordering": "ville"})

        self.assertEqual([e["ville"] for e in response.data["results"]], ["Antibes", "Nice"])
