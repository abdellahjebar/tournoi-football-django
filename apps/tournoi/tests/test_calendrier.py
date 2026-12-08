from collections import Counter

from django.test import TestCase

from apps.tournoi.models import Equipe, Match


def creer_equipes(nombre):
    return [Equipe.objects.create(nom=f"Équipe {n}", ville="Nice") for n in range(nombre)]


def paires():
    return [frozenset(p) for p in Match.objects.values_list("equipe_domicile", "equipe_exterieur")]


class GenererCalendrierTests(TestCase):
    def test_each_team_meets_every_other_team_once(self):
        equipes = creer_equipes(6)

        ajoutes = Match.objects.generer_calendrier()

        self.assertEqual(ajoutes, 6 * 5 // 2)
        self.assertEqual(len(paires()), len(set(paires())))
        for equipe in equipes:
            adversaires = {a for paire in paires() if equipe.pk in paire for a in paire} - {equipe.pk}
            self.assertEqual(len(adversaires), 5)
        self.assertFalse(Match.objects.joues().exists())

    def test_home_and_away_alternate(self):
        creer_equipes(4)

        Match.objects.generer_calendrier()

        a_domicile = Counter(Match.objects.values_list("equipe_domicile", flat=True))
        self.assertEqual(sorted(a_domicile.values()), [1, 1, 2, 2])

    def test_running_it_again_adds_nothing(self):
        creer_equipes(4)
        Match.objects.generer_calendrier()

        self.assertEqual(Match.objects.generer_calendrier(), 0)
        self.assertEqual(Match.objects.count(), 6)

    def test_existing_matches_are_kept_whichever_team_is_at_home(self):
        a, b, _ = creer_equipes(3)
        existant = Match.objects.create(equipe_domicile=b, equipe_exterieur=a, buts_domicile=2, buts_exterieur=2)

        self.assertEqual(Match.objects.generer_calendrier(), 2)

        self.assertEqual(Match.objects.count(), 3)
        existant.refresh_from_db()
        self.assertEqual((existant.buts_domicile, existant.buts_exterieur), (2, 2))

    def test_a_new_team_only_adds_its_own_matches(self):
        creer_equipes(3)
        Match.objects.generer_calendrier()
        nouvelle = Equipe.objects.create(nom="Nouvelle", ville="Nice")

        self.assertEqual(Match.objects.generer_calendrier(), 3)
        self.assertEqual(sum(nouvelle.pk in paire for paire in paires()), 3)

    def test_nothing_to_add_with_fewer_than_two_teams(self):
        self.assertEqual(Match.objects.generer_calendrier(), 0)
        creer_equipes(1)
        self.assertEqual(Match.objects.generer_calendrier(), 0)
