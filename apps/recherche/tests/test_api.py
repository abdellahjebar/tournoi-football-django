from unittest import mock

from django.test import override_settings
from django.urls import reverse
from elastic_transport import ConnectionError as ElasticConnectionError
from elasticsearch.dsl import Search
from rest_framework.test import APITestCase

from apps.tournoi.models import Equipe, Joueur, Poste

from .base import IndexTestCase

EQUIPES = reverse("api:recherche-equipes")
JOUEURS = reverse("api:recherche-joueurs")


class RechercheApiTests(IndexTestCase):
    def setUp(self):
        super().setUp()
        self.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        self.mbappe = Joueur.objects.create(nom="Kylian Mbappé", poste=Poste.ATTAQUANT, equipe=self.nice)
        self.maignan = Joueur.objects.create(nom="Mike Maignan", poste=Poste.GARDIEN)
        self.indexer_tout()

    def test_equipes(self):
        response = self.client.get(EQUIPES, {"q": "nic"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {
                "count": 1,
                "next": None,
                "previous": None,
                "results": [
                    {"id": self.nice.pk, "nom": "OGC Nice", "ville": "Nice", "nom_surligne": "OGC <mark>Nice</mark>"}
                ],
            },
        )

    def test_joueurs(self):
        response = self.client.get(JOUEURS, {"q": "kyl"})

        self.assertEqual(
            response.json()["results"],
            [
                {
                    "id": self.mbappe.pk,
                    "nom": "Kylian Mbappé",
                    "poste": "attaquant",
                    "poste_libelle": "Attaquant",
                    "equipe": {"id": self.nice.pk, "nom": "OGC Nice"},
                    "nom_surligne": "<mark>Kylian</mark> Mbappé",
                }
            ],
        )

    def test_joueurs_d_un_poste_sans_equipe(self):
        response = self.client.get(JOUEURS, {"poste": "gardien"})

        [joueur] = response.json()["results"]
        self.assertEqual((joueur["id"], joueur["equipe"]), (self.maignan.pk, None))


class RechercheApiErreursTests(APITestCase):
    def assertErreur(self, response, status, code):
        self.assertEqual(response.status_code, status)
        self.assertEqual(response.json()["error"]["code"], code)

    def test_parametres_invalides(self):
        cas = [
            (EQUIPES, {}),
            (EQUIPES, {"q": "x" * 101}),
            (JOUEURS, {}),
            (JOUEURS, {"q": ""}),
            (JOUEURS, {"poste": "libero"}),
        ]
        for url, parametres in cas:
            with self.subTest(url=url, parametres=parametres):
                self.assertErreur(self.client.get(url, parametres), 400, "invalid")

    @override_settings(ELASTICSEARCH_URL="")
    def test_503_sans_elasticsearch(self):
        response = self.client.get(EQUIPES, {"q": "nice"})

        self.assertErreur(response, 503, "search_unavailable")
        self.assertEqual(response.json()["error"]["message"], "La recherche est momentanément indisponible.")

    @override_settings(ELASTICSEARCH_URL="http://elasticsearch:9200")
    def test_503_quand_elasticsearch_ne_repond_pas(self):
        with mock.patch.object(Search, "count", side_effect=ElasticConnectionError("arrêté")):
            response = self.client.get(JOUEURS, {"q": "kyl"})

        self.assertErreur(response, 503, "search_unavailable")
