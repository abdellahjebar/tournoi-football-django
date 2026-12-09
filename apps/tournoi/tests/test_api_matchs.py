from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase

from apps.tournoi.api import EquipeViewSet, MatchViewSet
from apps.tournoi.models import MATCH_CONTRE_SOI, MATCH_DEJA_PROGRAMME, SCORE_INCOMPLET, Equipe, Match


class RoutesTests(APITestCase):
    def test_routes(self):
        self.assertEqual(reverse("api:match-list"), "/api/matchs/")
        self.assertEqual(reverse("api:match-detail", args=[1]), "/api/matchs/1/")
        self.assertEqual(reverse("api:match-generer"), "/api/matchs/generer/")
        self.assertEqual(reverse("api:equipe-classement"), "/api/equipes/classement/")

    def test_views(self):
        from django.urls import resolve

        self.assertIs(resolve("/api/matchs/").func.cls, MatchViewSet)
        self.assertIs(resolve("/api/equipes/classement/").func.cls, EquipeViewSet)


class MatchApiTests(APITestCase):
    url = "/api/matchs/"

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        cls.antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")

    def creer(self, **donnees):
        return self.client.post(self.url, donnees, format="json")

    def test_create_a_played_match(self):
        response = self.creer(
            equipe_domicile=self.nice.pk, equipe_exterieur=self.antibes.pk, buts_domicile=2, buts_exterieur=1
        )

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(
            response.data,
            {
                "id": Match.objects.get().pk,
                "equipe_domicile": self.nice.pk,
                "equipe_domicile_nom": "Cavigal",
                "buts_domicile": 2,
                "buts_exterieur": 1,
                "equipe_exterieur": self.antibes.pk,
                "equipe_exterieur_nom": "FC Antibes",
                "date": None,
                "joue": True,
                "buts": [],
            },
        )

    def test_create_a_match_to_play_then_enter_its_score(self):
        response = self.creer(equipe_domicile=self.nice.pk, equipe_exterieur=self.antibes.pk, date="2027-03-01")
        self.assertFalse(response.data["joue"])

        response = self.client.patch(f"{self.url}{response.data['id']}/", {"buts_domicile": 0, "buts_exterieur": 3})

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertTrue(response.data["joue"])

    def test_the_reverse_pair_is_refused_on_the_away_team(self):
        Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.antibes)

        response = self.creer(equipe_domicile=self.antibes.pk, equipe_exterieur=self.nice.pk)

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["error"]["details"], {"equipe_exterieur": [MATCH_DEJA_PROGRAMME]})

    def test_a_team_cannot_play_itself(self):
        response = self.creer(equipe_domicile=self.nice.pk, equipe_exterieur=self.nice.pk)

        self.assertEqual(response.data["error"]["details"], {"equipe_exterieur": [MATCH_CONTRE_SOI]})

    def test_half_score_and_negative_goals_are_refused(self):
        response = self.creer(equipe_domicile=self.nice.pk, equipe_exterieur=self.antibes.pk, buts_domicile=1)
        self.assertEqual(response.data["error"]["details"], {"non_field_errors": [SCORE_INCOMPLET]})

        response = self.creer(
            equipe_domicile=self.nice.pk, equipe_exterieur=self.antibes.pk, buts_domicile=-1, buts_exterieur=0
        )
        self.assertIn("buts_domicile", response.data["error"]["details"])

    def test_filters_by_team_and_by_played(self):
        joue = Match.objects.create(
            equipe_domicile=self.nice, equipe_exterieur=self.antibes, buts_domicile=1, buts_exterieur=1
        )
        a_jouer = Match.objects.create(equipe_domicile=self.monaco, equipe_exterieur=self.nice)
        autre = Match.objects.create(equipe_domicile=self.antibes, equipe_exterieur=self.monaco)

        def ids(**params):
            return [m["id"] for m in self.client.get(self.url, params).data["results"]]

        self.assertEqual(ids(equipe=self.nice.pk), [joue.pk, a_jouer.pk])
        self.assertEqual(ids(joue="true"), [joue.pk])
        self.assertEqual(ids(joue="false"), [a_jouer.pk, autre.pk])
        self.assertEqual(ids(search="monaco"), [a_jouer.pk, autre.pk])

    def test_list_query_count_does_not_grow_with_matches(self):
        Match.objects.generer_calendrier()

        with self.assertNumQueries(3):  # count, page with both teams, scorers of the page
            self.client.get(self.url)

    def test_generate_the_missing_matches(self):
        response = self.client.post(f"{self.url}generer/")

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data, {"matchs_ajoutes": 3})

        response = self.client.post(f"{self.url}generer/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data, {"matchs_ajoutes": 0})


class ClassementApiTests(APITestCase):
    url = "/api/equipes/classement/"

    def test_standings_sorted_by_points_without_pagination(self):
        nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        Match.objects.create(equipe_domicile=nice, equipe_exterieur=antibes, buts_domicile=0, buts_exterieur=2)

        with self.assertNumQueries(1):
            response = self.client.get(self.url)

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data[0],
            {
                "rang": 1,
                "equipe": antibes.pk,
                "nom": "FC Antibes",
                "ville": "Antibes",
                "joues": 1,
                "victoires": 1,
                "nuls": 0,
                "defaites": 0,
                "buts_marques": 2,
                "buts_recus": 0,
                "difference": 2,
                "points": 3,
            },
        )
        self.assertEqual([(e["nom"], e["points"]) for e in response.data], [("FC Antibes", 3), ("Cavigal", 0)])


class SuppressionEquipeTests(APITestCase):
    def test_a_team_with_matches_is_protected_with_a_409(self):
        nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        Match.objects.create(equipe_domicile=nice, equipe_exterieur=antibes)

        response = self.client.delete(f"/api/equipes/{nice.pk}/")

        self.assertEqual(response.status_code, status.HTTP_409_CONFLICT)
        self.assertEqual(response.data["error"]["message"], "Suppression impossible : 1 match en dépend.")
        self.assertTrue(Equipe.objects.filter(pk=nice.pk).exists())

    def test_a_team_without_matches_can_be_deleted(self):
        nice = Equipe.objects.create(nom="Cavigal", ville="Nice")

        self.assertEqual(self.client.delete(f"/api/equipes/{nice.pk}/").status_code, status.HTTP_204_NO_CONTENT)
