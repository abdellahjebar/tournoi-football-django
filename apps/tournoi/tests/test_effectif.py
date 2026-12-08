import threading

from django.core.exceptions import ValidationError
from django.db import connection
from django.test import TestCase, TransactionTestCase

from apps.tournoi.models import Equipe, Joueur, Poste


def remplir(equipe, nombre):
    Joueur.objects.bulk_create(Joueur(nom=f"Joueur {n}", poste=Poste.MILIEU, equipe=equipe) for n in range(nombre))


class EffectifTests(TestCase):
    def setUp(self):
        self.equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")

    def test_squad_size_is_counted_and_teams_stay_sorted_by_name(self):
        remplir(self.equipe, 3)
        Equipe.objects.create(nom="as Monaco", ville="Monaco")

        equipes = Equipe.objects.avec_effectif()

        self.assertTrue(equipes.ordered)
        self.assertEqual([(e.nom, e.nb_joueurs) for e in equipes], [("as Monaco", 0), ("Cavigal", 3)])

    def test_a_team_accepts_its_11th_player(self):
        remplir(self.equipe, 10)

        joueur = Joueur(nom="Onzième", poste=Poste.ATTAQUANT, equipe=self.equipe)
        joueur.full_clean()
        joueur.save()

        self.assertEqual(self.equipe.joueurs.count(), Equipe.MAX_JOUEURS)

    def test_a_full_team_refuses_a_12th_player_on_the_team_field(self):
        remplir(self.equipe, 11)

        with self.assertRaises(ValidationError) as ctx:
            Joueur(nom="Douzième", poste=Poste.ATTAQUANT, equipe=self.equipe).full_clean()

        self.assertEqual(
            ctx.exception.message_dict,
            {"equipe": ["Cavigal compte déjà 11 joueurs, le maximum pour une équipe."]},
        )

    def test_a_player_of_a_full_team_can_still_be_edited(self):
        remplir(self.equipe, 11)
        joueur = self.equipe.joueurs.first()
        joueur.poste = Poste.DEFENSEUR

        joueur.full_clean()
        joueur.save()

    def test_moving_a_player_into_a_full_team_is_refused(self):
        remplir(self.equipe, 11)
        autre = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        joueur = Joueur.objects.create(nom="Transfert", poste=Poste.MILIEU, equipe=autre)
        joueur.equipe = self.equipe

        with self.assertRaises(ValidationError):
            joueur.full_clean()

    def test_a_player_without_team_is_not_limited(self):
        remplir(self.equipe, 11)

        Joueur(nom="Libre", poste=Poste.GARDIEN).full_clean()

    def test_saving_checks_the_limit_even_without_full_clean(self):
        remplir(self.equipe, 11)

        with self.assertRaises(ValidationError):
            Joueur(nom="Douzième", poste=Poste.ATTAQUANT, equipe=self.equipe).save()

        self.assertEqual(self.equipe.joueurs.count(), Equipe.MAX_JOUEURS)


class EffectifConcurrencyTests(TransactionTestCase):
    """Two requests add the 11th player at the same time: only one may succeed."""

    def test_simultaneous_additions_never_exceed_the_limit(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        remplir(equipe, 10)
        start = threading.Barrier(2)
        refused = []

        def ajouter(nom):
            try:
                joueur = Joueur(nom=nom, poste=Poste.ATTAQUANT, equipe=equipe)
                joueur.full_clean()  # both requests see 10 players here
                start.wait()
                joueur.save()
            except ValidationError:
                refused.append(nom)
            finally:
                connection.close()

        threads = [threading.Thread(target=ajouter, args=(nom,)) for nom in ("A", "B")]
        for thread in threads:
            thread.start()
        for thread in threads:
            thread.join()

        self.assertEqual(equipe.joueurs.count(), Equipe.MAX_JOUEURS)
        self.assertEqual(len(refused), 1)
