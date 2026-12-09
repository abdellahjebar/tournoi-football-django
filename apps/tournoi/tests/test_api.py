from django.urls import resolve, reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tournoi.api import EquipeViewSet, JoueurViewSet
from apps.tournoi.models import NOM_EQUIPE_DEJA_PRIS, Equipe, Joueur, Poste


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

        self.assertEqual(
            response.data,
            {
                "id": self.cavigal.pk,
                "nom": "Cavigal",
                "ville": "Nice",
                "capitaine": None,
                "capitaine_nom": None,
                "nb_joueurs": 0,
            },
        )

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

    def test_default_order_is_by_name_whatever_the_case(self):
        Equipe.objects.create(nom="as Monaco", ville="Monaco")

        response = self.client.get(self.url)

        self.assertEqual([e["nom"] for e in response.data["results"]], ["as Monaco", "Cavigal", "FC Antibes"])


class JoueurRoutesTests(APITestCase):
    def test_collection_and_item_routes(self):
        self.assertEqual(reverse("api:joueur-list"), "/api/joueurs/")
        self.assertEqual(reverse("api:joueur-detail", args=[3]), "/api/joueurs/3/")
        self.assertIs(resolve("/api/joueurs/3/").func.cls, JoueurViewSet)

    def test_team_players_action_route(self):
        self.assertEqual(reverse("api:equipe-joueurs", args=[7]), "/api/equipes/7/joueurs/")


class JoueurApiTests(APITestCase):
    url = "/api/joueurs/"

    def setUp(self):
        self.cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        self.antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        self.lloris = Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=self.cavigal)
        self.mbappe = Joueur.objects.create(nom="Kylian Mbappé", poste=Poste.ATTAQUANT, equipe=self.antibes)
        self.libre = Joueur.objects.create(nom="Libre", poste=Poste.MILIEU)

    def names(self, response):
        return [j["nom"] for j in response.data["results"]]

    def test_list_without_extra_queries_per_player(self):
        with self.assertNumQueries(2):  # count + page, team names joined
            response = self.client.get(self.url)

        self.assertEqual(self.names(response), ["Hugo Lloris", "Kylian Mbappé", "Libre"])

    def test_create_a_player_in_a_team(self):
        response = self.client.post(self.url, {"nom": "Zinédine", "poste": "milieu", "equipe": self.cavigal.pk})

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["equipe_nom"], "Cavigal")
        self.assertEqual(self.cavigal.joueurs.count(), 2)

    def test_create_a_player_without_team(self):
        response = self.client.post(self.url, {"nom": "Remplaçant", "poste": "defenseur"}, format="json")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIsNone(response.data["equipe"])

    def test_a_12th_player_is_refused_on_the_team_field(self):
        Joueur.objects.bulk_create(Joueur(nom=f"J{n}", poste=Poste.MILIEU, equipe=self.cavigal) for n in range(10))

        response = self.client.post(self.url, {"nom": "Douzième", "poste": "attaquant", "equipe": self.cavigal.pk})

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(
            response.data["error"]["details"],
            {"equipe": ["Cavigal compte déjà 11 joueurs, le maximum pour une équipe."]},
        )
        self.assertEqual(self.cavigal.joueurs.count(), Equipe.MAX_JOUEURS)

    def test_assign_a_player_to_a_team(self):
        response = self.client.patch(f"{self.url}{self.libre.pk}/", {"equipe": self.antibes.pk}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["equipe_nom"], "FC Antibes")

    def test_remove_a_player_from_his_team(self):
        response = self.client.patch(f"{self.url}{self.lloris.pk}/", {"equipe": None}, format="json")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIsNone(response.data["equipe"])

    def test_filter_by_team(self):
        self.assertEqual(self.names(self.client.get(self.url, {"equipe": self.cavigal.pk})), ["Hugo Lloris"])

    def test_filter_by_position(self):
        self.assertEqual(self.names(self.client.get(self.url, {"poste": "attaquant"})), ["Kylian Mbappé"])

    def test_filter_players_without_team(self):
        self.assertEqual(self.names(self.client.get(self.url, {"sans_equipe": "true"})), ["Libre"])

    def test_search_by_name(self):
        self.assertEqual(self.names(self.client.get(self.url, {"search": "mbap"})), ["Kylian Mbappé"])

    def test_delete(self):
        response = self.client.delete(f"{self.url}{self.libre.pk}/")

        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)


class EquipeJoueursActionTests(APITestCase):
    def setUp(self):
        self.equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=self.equipe)
        Joueur.objects.create(nom="Autre équipe", poste=Poste.MILIEU)

    def test_lists_only_the_team_players(self):
        response = self.client.get(f"/api/equipes/{self.equipe.pk}/joueurs/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual([j["nom"] for j in response.data], ["Hugo Lloris"])

    def test_unknown_team(self):
        self.assertEqual(self.client.get("/api/equipes/999999/joueurs/").status_code, status.HTTP_404_NOT_FOUND)

    def test_team_list_shows_the_player_count_in_one_query(self):
        with self.assertNumQueries(2):
            response = self.client.get("/api/equipes/")

        self.assertEqual(response.data["results"][0]["nb_joueurs"], 1)

    def test_teams_can_be_sorted_by_player_count(self):
        Equipe.objects.create(nom="AS Vide", ville="Nice")

        response = self.client.get("/api/equipes/", {"ordering": "-nb_joueurs"})

        self.assertEqual([e["nom"] for e in response.data["results"]], ["Cavigal", "AS Vide"])

    def test_deleting_a_team_keeps_its_players(self):
        self.client.delete(f"/api/equipes/{self.equipe.pk}/")

        self.assertTrue(Joueur.objects.filter(nom="Hugo Lloris", equipe=None).exists())
