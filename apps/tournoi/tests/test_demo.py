from io import StringIO

from django.core.management import CommandError, call_command
from django.db.models import Count
from django.test import TestCase

from apps.tournoi.models import But, Equipe, Joueur, Match, Poste


def demo(*args):
    sortie = StringIO()
    call_command("demo", *args, stdout=sortie)
    return sortie.getvalue()


class DemoCommandTests(TestCase):
    def test_creates_a_consistent_tournament(self):
        sortie = demo()

        self.assertEqual(Equipe.objects.count(), 6)
        self.assertEqual(Joueur.objects.count(), 65)
        self.assertEqual(Match.objects.count(), 15)
        self.assertEqual(Match.objects.joues().count(), 9)
        self.assertIn("6 équipes, 65 joueurs, 15 matchs dont 9 joués", sortie)
        for equipe in Equipe.objects.annotate(n=Count("joueurs")):
            self.assertLessEqual(equipe.n, Equipe.MAX_JOUEURS)
            self.assertEqual(equipe.capitaine.equipe, equipe)
        self.assertEqual(Joueur.objects.filter(equipe__isnull=True).count(), 3)

    def test_every_team_meets_every_other_once_one_match_day_a_week(self):
        demo()

        paires = {frozenset(p) for p in Match.objects.values_list("equipe_domicile", "equipe_exterieur")}
        self.assertEqual(len(paires), 15)
        for jour in Match.objects.values("date").annotate(n=Count("pk")):
            self.assertEqual(jour["n"], 3)
        self.assertFalse(Match.objects.filter(date__isnull=True).exists())

    def test_every_goal_has_a_scorer_of_the_right_team(self):
        demo()

        for match in Match.objects.joues():
            self.assertEqual(match.buts.filter(equipe=match.equipe_domicile).count(), match.buts_domicile)
            self.assertEqual(match.buts.filter(equipe=match.equipe_exterieur).count(), match.buts_exterieur)
        self.assertFalse(But.objects.filter(joueur__poste=Poste.GARDIEN).exists())
        self.assertFalse(But.objects.filter(match__buts_domicile__isnull=True).exists())

    def test_the_draw_is_reproducible(self):
        demo()
        premier = list(Joueur.objects.order_by("nom").values_list("nom", flat=True))

        demo("--reset")

        self.assertEqual(list(Joueur.objects.order_by("nom").values_list("nom", flat=True)), premier)

    def test_refuses_to_mix_with_existing_data(self):
        Equipe.objects.create(nom="Club existant", ville="Nice")

        with self.assertRaisesMessage(CommandError, "relancez avec --reset"):
            demo()
        self.assertEqual(Equipe.objects.count(), 1)

    def test_if_empty_fills_an_empty_database(self):
        demo("--if-empty")

        self.assertEqual(Equipe.objects.count(), 6)

    def test_if_empty_leaves_existing_data_alone(self):
        Equipe.objects.create(nom="Club existant", ville="Nice")

        sortie = demo("--if-empty")

        self.assertEqual(list(Equipe.objects.values_list("nom", flat=True)), ["Club existant"])
        self.assertIn("non chargé", sortie)

    def test_reset_and_if_empty_are_exclusive(self):
        with self.assertRaisesMessage(CommandError, "s'excluent"):
            demo("--reset", "--if-empty")

    def test_reset_replaces_everything_even_protected_rows(self):
        demo()
        Joueur.objects.create(nom="Joueur ajouté", poste=Poste.MILIEU)

        demo("--reset")

        self.assertFalse(Joueur.objects.filter(nom="Joueur ajouté").exists())
        self.assertEqual(Equipe.objects.count(), 6)
