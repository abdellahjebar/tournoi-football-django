from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from apps.tournoi.models import Equipe, Joueur, Poste


class JoueurModelTests(TestCase):
    def setUp(self):
        self.equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")

    def test_str_is_the_name(self):
        self.assertEqual(str(Joueur(nom="Hugo Lloris", poste=Poste.GARDIEN)), "Hugo Lloris")

    def test_positions_offered(self):
        self.assertEqual(Poste.labels, ["Gardien", "Défenseur", "Milieu", "Attaquant"])

    def test_a_player_belongs_to_a_team(self):
        joueur = Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=self.equipe)

        self.assertEqual(joueur.equipe, self.equipe)
        self.assertEqual(list(self.equipe.joueurs.all()), [joueur])

    def test_a_player_may_have_no_team_yet(self):
        Joueur(nom="Hugo Lloris", poste=Poste.GARDIEN).full_clean()

    def test_name_and_position_are_required(self):
        with self.assertRaises(ValidationError) as ctx:
            Joueur(nom="", poste="").full_clean()

        self.assertEqual(set(ctx.exception.message_dict), {"nom", "poste"})

    def test_unknown_position_is_rejected(self):
        with self.assertRaises(ValidationError) as ctx:
            Joueur(nom="Hugo Lloris", poste="libero").full_clean()

        self.assertIn("poste", ctx.exception.message_dict)

    def test_the_database_also_rejects_an_unknown_position(self):
        with self.assertRaises(IntegrityError):
            Joueur.objects.create(nom="Hugo Lloris", poste="libero")

    def test_deleting_a_team_frees_its_players(self):
        joueur = Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=self.equipe)

        self.equipe.delete()

        joueur.refresh_from_db()
        self.assertIsNone(joueur.equipe)

    def test_players_are_sorted_by_name_whatever_the_case(self):
        for nom in ["zinedine", "Antoine", "Basile"]:
            Joueur.objects.create(nom=nom, poste=Poste.MILIEU)

        self.assertEqual(list(Joueur.objects.values_list("nom", flat=True)), ["Antoine", "Basile", "zinedine"])
