from unittest import mock

from django.db import transaction
from django.test import TestCase, override_settings
from elastic_transport import ConnectionError as ElasticConnectionError
from elasticsearch import NotFoundError
from elasticsearch.dsl.connections import connections

from apps.recherche.documents import EquipeDocument, JoueurDocument
from apps.recherche.signals import OnCommitSignalProcessor
from apps.tournoi.models import Equipe, Joueur, Match, Poste

from .base import IndexTestCase


class SynchronisationTests(IndexTestCase):
    def test_une_equipe_creee_est_indexee_apres_validation(self):
        with self.captureOnCommitCallbacks(execute=True):
            equipe = Equipe.objects.create(nom="OGC Nice", ville="Nice")

        self.assertEqual(EquipeDocument.get(id=equipe.pk).nom, "OGC Nice")

    def test_une_transaction_annulee_n_indexe_rien(self):
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            try:
                with transaction.atomic():
                    Equipe.objects.create(nom="OGC Nice", ville="Nice")
                    raise RuntimeError
            except RuntimeError:
                pass

        self.assertEqual(callbacks, [])
        self.assertEqual(EquipeDocument.search().count(), 0)

    def test_renommer_une_equipe_reindexe_ses_joueurs(self):
        equipe = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        joueur = Joueur.objects.create(nom="Kylian Mbappé", poste=Poste.ATTAQUANT, equipe=equipe)
        self.indexer_tout()

        with self.captureOnCommitCallbacks(execute=True):
            equipe.nom = "Nice Côte d'Azur"
            equipe.save()

        self.assertEqual(JoueurDocument.get(id=joueur.pk).equipe.nom, "Nice Côte d'Azur")

    def test_supprimer_une_equipe_retire_l_equipe_et_libere_ses_joueurs(self):
        equipe = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        joueur = Joueur.objects.create(nom="Kylian Mbappé", poste=Poste.ATTAQUANT, equipe=equipe)
        self.indexer_tout()

        equipe_id = equipe.pk
        with self.captureOnCommitCallbacks(execute=True):
            equipe.delete()

        with self.assertRaises(NotFoundError):
            EquipeDocument.get(id=equipe_id)
        self.assertFalse(JoueurDocument.get(id=joueur.pk).to_dict().get("equipe"))

    def test_supprimer_une_equipe_sans_joueur(self):
        equipe = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        self.indexer_tout()

        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            equipe.delete()

        self.assertEqual(len(callbacks), 1)
        self.assertEqual(EquipeDocument.search().count(), 0)

    def test_supprimer_un_joueur_le_retire_de_l_index(self):
        joueur = Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN)
        self.indexer_tout()

        with self.captureOnCommitCallbacks(execute=True):
            joueur.delete()

        self.assertEqual(JoueurDocument.search().count(), 0)

    def test_une_erreur_d_elasticsearch_est_journalisee_sans_bloquer_l_enregistrement(self):
        with (
            mock.patch("apps.recherche.signals.registry.update", side_effect=ElasticConnectionError("arrêté")),
            self.assertLogs("apps.recherche.signals", level="ERROR") as journal,
            self.captureOnCommitCallbacks(execute=True),
        ):
            equipe = Equipe.objects.create(nom="OGC Nice", ville="Nice")

        self.assertTrue(Equipe.objects.filter(pk=equipe.pk).exists())
        self.assertIn("search_index --rebuild", journal.output[0])


class SuiviTests(TestCase):
    """Which saves are followed, without Elasticsearch: only the commit callbacks are counted."""

    @override_settings(ELASTICSEARCH_DSL_AUTOSYNC=False)
    def test_rien_n_est_suivi_quand_la_synchronisation_est_desactivee(self):
        with self.captureOnCommitCallbacks() as callbacks:
            equipe = Equipe.objects.create(nom="OGC Nice", ville="Nice")
            equipe.delete()

        self.assertEqual(callbacks, [])

    @override_settings(ELASTICSEARCH_DSL_AUTOSYNC=True)
    def test_un_modele_absent_de_l_index_n_est_pas_suivi(self):
        domicile = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        exterieur = Equipe.objects.create(nom="AS Monaco", ville="Monaco")

        with self.captureOnCommitCallbacks() as callbacks:
            Match.objects.create(equipe_domicile=domicile, equipe_exterieur=exterieur)

        self.assertEqual(callbacks, [])

    @override_settings(ELASTICSEARCH_DSL_AUTOSYNC=True)
    def test_teardown_debranche_le_processeur(self):
        processeur = OnCommitSignalProcessor(connections)
        processeur.teardown()

        with self.captureOnCommitCallbacks() as callbacks:
            Equipe.objects.create(nom="OGC Nice", ville="Nice")

        # Only the processor set up by django_elasticsearch_dsl is still connected.
        self.assertEqual(len(callbacks), 1)
