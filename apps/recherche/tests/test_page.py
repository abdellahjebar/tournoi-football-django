from unittest import mock

from django.test import TestCase, override_settings
from django.urls import reverse
from elastic_transport import ConnectionError as ElasticConnectionError
from elasticsearch.dsl import Search

from apps.tournoi.models import Equipe, Joueur, Poste

from .base import IndexTestCase

URL = reverse("recherche:recherche")
BANDEAU = "Recherche simplifiée"


@override_settings(ELASTICSEARCH_URL="")
class PageRechercheEnBaseTests(TestCase):
    """Without Elasticsearch the page searches the database and says so."""

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        Equipe.objects.create(nom="<b>Gras</b> FC", ville="Vence")
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=cls.nice)
        Joueur.objects.create(nom="Mike Maignan", poste=Poste.GARDIEN)
        Joueur.objects.create(nom="Kylian Mbappé", poste=Poste.ATTAQUANT, equipe=cls.nice)

    def test_sans_recherche_invite_a_chercher(self):
        response = self.client.get(URL)

        self.assertContains(response, "Cherchez une équipe ou un joueur.")
        self.assertNotContains(response, BANDEAU)
        self.assertContains(response, 'aria-current="page" data-recherche-lien')
        self.assertContains(response, "data-recherche-champ")

    def test_repli_en_base_annonce(self):
        response = self.client.get(URL, {"q": "nice"})

        self.assertContains(response, BANDEAU)
        self.assertContains(response, "OGC Nice")
        # Hugo Lloris and Kylian Mbappé play for OGC Nice.
        self.assertContains(response, "Hugo Lloris")
        self.assertContains(response, "3 résultats")

    def test_les_noms_sont_echappes(self):
        response = self.client.get(URL, {"q": "gras"})

        self.assertContains(response, "&lt;b&gt;Gras&lt;/b&gt; FC")
        self.assertNotContains(response, "<b>Gras</b>")

    def test_aucun_resultat(self):
        response = self.client.get(URL, {"q": "zzz"})

        self.assertContains(response, "Aucun résultat pour cette recherche.")

    def test_filtre_par_poste_seulement_parmi_les_joueurs(self):
        response = self.client.get(URL, {"type": "joueurs", "poste": "gardien"})

        self.assertEqual([j.nom for j in response.context["sections"][0].page], ["Hugo Lloris", "Mike Maignan"])
        self.assertContains(response, 'aria-label="Filtrer par poste"')
        self.assertContains(response, 'name="poste" value="gardien" form="recherche-formulaire"')

    def test_un_poste_hors_des_joueurs_est_ignore(self):
        response = self.client.get(URL, {"poste": "gardien"})

        self.assertEqual(response.context["poste"], "")
        self.assertContains(response, "Cherchez une équipe ou un joueur.")
        self.assertNotContains(response, 'aria-label="Filtrer par poste"')

    def test_un_type_inconnu_revient_a_tout(self):
        response = self.client.get(URL, {"q": "nice", "type": "matchs"})

        self.assertEqual(response.context["type"], "")
        self.assertEqual([section.cle for section in response.context["sections"]], ["equipes", "joueurs"])

    def test_la_recherche_est_limitee_a_100_caracteres(self):
        response = self.client.get(URL, {"q": "a" * 150})

        self.assertEqual(response.context["query"], "a" * 100)


@override_settings(ELASTICSEARCH_URL="")
class PageRecherchePaginationTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        Equipe.objects.bulk_create(Equipe(nom=f"Équipe {n:02}", ville="Nice") for n in range(1, 26))

    def test_tout_montre_le_debut_et_un_lien_vers_la_liste(self):
        response = self.client.get(URL, {"q": "nice"})

        section = response.context["sections"][0]
        self.assertEqual(len(section.page), 5)
        self.assertEqual(section.voir_tout_url, "?q=nice&type=equipes")
        self.assertContains(response, "Voir les 25 équipes")

    def test_une_liste_se_lit_par_page(self):
        response = self.client.get(URL, {"q": "nice", "type": "equipes", "page": "2"})

        [section] = response.context["sections"]
        self.assertEqual([e.nom for e in section.page], [f"Équipe {n}" for n in range(21, 26)])
        self.assertEqual(section.voir_tout_url, "")
        self.assertContains(response, 'aria-label="Pages des résultats"')


class PageRechercheHtmxTests(TestCase):
    def test_htmx_ne_rend_que_les_resultats(self):
        response = self.client.get(URL, {"q": "nice"}, headers={"HX-Request": "true", "HX-Target": "resultats"})

        self.assertTemplateUsed(response, "recherche/_resultats.html")
        self.assertTemplateNotUsed(response, "recherche/recherche.html")

    def test_restauration_de_l_historique_rend_toute_la_page(self):
        headers = {"HX-Request": "true", "HX-Target": "resultats", "HX-History-Restore-Request": "true"}
        response = self.client.get(URL, {"q": "nice"}, headers=headers)

        self.assertTemplateUsed(response, "recherche/recherche.html")

    def test_la_loupe_et_son_raccourci_sont_sur_chaque_page(self):
        response = self.client.get(reverse("tournoi:accueil"))

        self.assertContains(response, 'aria-keyshortcuts="/"')
        self.assertNotContains(response, 'aria-current="page" data-recherche-lien')


@override_settings(ELASTICSEARCH_URL="http://elasticsearch:9200")
class PageRechercheElasticsearchEnPanneTests(TestCase):
    def test_repli_journalise_quand_elasticsearch_ne_repond_pas(self):
        Equipe.objects.create(nom="OGC Nice", ville="Nice")
        with (
            mock.patch.object(Search, "count", side_effect=ElasticConnectionError("arrêté")),
            self.assertLogs("apps.recherche.views", level="WARNING"),
        ):
            response = self.client.get(URL, {"q": "nice"})

        self.assertContains(response, BANDEAU)
        self.assertContains(response, "OGC Nice")


class PageRechercheIndexTests(IndexTestCase):
    def test_resultats_d_elasticsearch_surlignes(self):
        Equipe.objects.create(nom="OGC Nice", ville="Nice")
        self.indexer_tout()

        response = self.client.get(URL, {"q": "ni"})

        self.assertContains(response, "OGC <mark>Nice</mark>", html=False)
        self.assertNotContains(response, BANDEAU)
