from unittest import mock

from django.test import SimpleTestCase, override_settings
from elastic_transport import ConnectionError as ElasticConnectionError
from elasticsearch.dsl import Search

from apps.recherche.services import (
    EquipeDuJoueur,
    RechercheIndisponible,
    etat_recherche,
    rechercher_equipes,
    rechercher_joueurs,
    surligner,
)
from apps.tournoi.models import Equipe, Joueur, Poste

from .base import IndexTestCase


class RechercheTests(IndexTestCase):
    def setUp(self):
        super().setUp()
        nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        Equipe.objects.create(nom="Cavigal Nice", ville="Nice")
        Equipe.objects.create(nom="AS Saint-Étienne", ville="Saint-Étienne")
        carros = Equipe.objects.create(nom="Carros FC", ville="Carros")
        Equipe.objects.create(nom="L'<Étoile> & Co", ville="Vence")
        self.nice = nice
        Joueur.objects.create(nom="Kylian Mbappé", poste=Poste.ATTAQUANT, equipe=nice)
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=nice)
        Joueur.objects.create(nom="Mike Maignan", poste=Poste.GARDIEN)
        Joueur.objects.create(nom="Antoine Griezmann", poste=Poste.ATTAQUANT, equipe=carros)
        self.indexer_tout()

    def noms(self, resultats):
        return [resultat.nom for resultat in resultats[0:20]]

    def test_le_debut_d_un_mot_suffit(self):
        resultats = rechercher_equipes("ni")

        self.assertEqual(self.noms(resultats), ["Cavigal Nice", "OGC Nice"])
        self.assertEqual(resultats[0:1][0].nom_surligne, "Cavigal <mark>Nice</mark>")

    def test_les_accents_ne_comptent_pas(self):
        self.assertEqual(self.noms(rechercher_equipes("saint etienne")), ["AS Saint-Étienne"])

    def test_une_faute_de_frappe_est_toleree(self):
        resultats = rechercher_equipes("carors fc")

        self.assertEqual(self.noms(resultats), ["Carros FC"])
        self.assertEqual(resultats[0:1][0].nom_surligne, "<mark>Carros</mark> <mark>FC</mark>")

    def test_une_faute_dans_le_dernier_mot_est_toleree(self):
        self.assertEqual(self.noms(rechercher_equipes("carors")), ["Carros FC"])
        self.assertEqual(self.noms(rechercher_joueurs("mbape")), ["Kylian Mbappé"])

    def test_la_ville_compte(self):
        self.assertEqual(self.noms(rechercher_equipes("vence")), ["L'<Étoile> & Co"])

    def test_le_nom_surligne_est_echappe(self):
        equipe = rechercher_equipes("etoile")[0:1][0]

        self.assertEqual(equipe.nom_surligne, "L&#x27;&lt;<mark>Étoile</mark>&gt; &amp; Co")

    def test_un_joueur_par_le_nom_de_son_equipe(self):
        joueurs = rechercher_joueurs("ogc nice")[0:20]

        self.assertEqual(sorted(joueur.nom for joueur in joueurs), ["Hugo Lloris", "Kylian Mbappé"])
        self.assertEqual(joueurs[0].equipe, EquipeDuJoueur(id=self.nice.pk, nom="OGC Nice"))

    def test_un_joueur_par_son_poste_ecrit(self):
        joueurs = rechercher_joueurs("att")[0:20]

        self.assertEqual(sorted(joueur.nom for joueur in joueurs), ["Antoine Griezmann", "Kylian Mbappé"])
        # A three-letter word allows no typo: « Antoine » is not highlighted for « att ».
        self.assertEqual({joueur.nom_surligne for joueur in joueurs}, {"Antoine Griezmann", "Kylian Mbappé"})

    def test_filtre_sur_un_poste_trie_par_nom(self):
        joueurs = rechercher_joueurs(poste=Poste.GARDIEN)[0:20]

        self.assertEqual([joueur.nom for joueur in joueurs], ["Hugo Lloris", "Mike Maignan"])
        self.assertEqual(joueurs[1].nom_surligne, "Mike Maignan")
        self.assertIsNone(joueurs[1].equipe)
        self.assertEqual(joueurs[1].poste_libelle, "Gardien")

    def test_texte_et_poste_ensemble(self):
        self.assertEqual(self.noms(rechercher_joueurs("nice", poste=Poste.GARDIEN)), ["Hugo Lloris"])

    def test_resultats_comptes_et_lus_par_page(self):
        resultats = rechercher_equipes("nice")

        self.assertEqual(resultats.count(), 2)
        self.assertEqual(len(resultats), 2)
        self.assertEqual(len(resultats[1:2]), 1)


class RechercheIndisponibleTests(SimpleTestCase):
    @override_settings(ELASTICSEARCH_URL="")
    def test_sans_elasticsearch_configure(self):
        with self.assertRaises(RechercheIndisponible):
            rechercher_equipes("nice")

    @override_settings(ELASTICSEARCH_URL="http://elasticsearch:9200")
    def test_elasticsearch_ne_repond_pas(self):
        erreur = ElasticConnectionError("arrêté")
        with (
            mock.patch.object(Search, "count", side_effect=erreur),
            mock.patch.object(Search, "execute", side_effect=erreur),
        ):
            resultats = rechercher_joueurs(poste=Poste.GARDIEN)
            with self.assertRaises(RechercheIndisponible):
                resultats.count()
            with self.assertRaises(RechercheIndisponible):
                resultats[0:20]


class SurlignerTests(SimpleTestCase):
    def test_echappe_le_texte_puis_ajoute_les_marques(self):
        self.assertEqual(surligner("<b>Nice</b>", "<b>Nice</b>"), "&lt;b&gt;<mark>Nice</mark>&lt;/b&gt;")

    def test_sans_fragment_rend_le_texte_echappe(self):
        self.assertEqual(surligner(None, "L'Étoile"), "L&#x27;Étoile")


class EtatRechercheTests(SimpleTestCase):
    @override_settings(ELASTICSEARCH_URL="")
    def test_desactivee(self):
        self.assertEqual(etat_recherche(), "disabled")

    @override_settings(ELASTICSEARCH_URL="http://elasticsearch:9200")
    def test_selon_la_reponse_d_elasticsearch(self):
        cas = [(True, "ok"), (False, "unreachable"), (ElasticConnectionError("arrêté"), "unreachable")]
        for reponse, etat in cas:
            with self.subTest(reponse=reponse):
                client = mock.Mock()
                ping = client.options.return_value.ping
                if isinstance(reponse, Exception):
                    ping.side_effect = reponse
                else:
                    ping.return_value = reponse
                with mock.patch("apps.recherche.services.connections.get_connection", return_value=client):
                    self.assertEqual(etat_recherche(), etat)
                client.options.assert_called_once_with(request_timeout=1)
