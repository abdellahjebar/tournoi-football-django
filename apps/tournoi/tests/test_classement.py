from django.test import TestCase

from apps.tournoi.models import Equipe, Match


def jouer(domicile, buts_domicile, buts_exterieur, exterieur):
    return Match.objects.create(
        equipe_domicile=domicile, equipe_exterieur=exterieur, buts_domicile=buts_domicile, buts_exterieur=buts_exterieur
    )


def ligne(equipe):
    champs = ("rang", "joues", "victoires", "nuls", "defaites", "buts_marques", "buts_recus", "difference", "points")
    return (equipe.nom, *(getattr(equipe, champ) for champ in champs))


class ClassementTests(TestCase):
    def test_small_tournament_computed_by_hand(self):
        cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        grasse = Equipe.objects.create(nom="Grasse FC", ville="Grasse")
        jouer(cavigal, 2, 1, antibes)
        jouer(monaco, 0, 0, cavigal)
        jouer(antibes, 3, 0, monaco)
        Match.objects.create(equipe_domicile=grasse, equipe_exterieur=cavigal)  # not played: not counted

        with self.assertNumQueries(1):
            lignes = [ligne(equipe) for equipe in Equipe.objects.classement()]

        self.assertEqual(
            lignes,
            [
                # nom, rang, joués, V, N, D, buts marqués, buts reçus, différence, points
                ("Cavigal", 1, 2, 1, 1, 0, 2, 1, 1, 4),
                ("FC Antibes", 2, 2, 1, 0, 1, 4, 2, 2, 3),
                ("AS Monaco", 3, 2, 0, 1, 1, 0, 3, -3, 1),
                ("Grasse FC", 4, 0, 0, 0, 0, 0, 0, 0, 0),
            ],
        )

    def test_points_follow_the_scale(self):
        self.assertEqual((Match.POINTS_VICTOIRE, Match.POINTS_NUL, Match.POINTS_DEFAITE), (3, 1, 0))

    def test_equal_points_are_decided_by_goals_scored_not_by_goal_difference(self):
        x = Equipe.objects.create(nom="X", ville="Nice")
        y = Equipe.objects.create(nom="Y", ville="Nice")
        z = Equipe.objects.create(nom="Z", ville="Nice")
        jouer(x, 2, 0, z)  # X: 3 points, 2 goals scored, difference +2
        jouer(z, 3, 4, y)  # Y: 3 points, 4 goals scored, difference +1

        self.assertEqual([(e.nom, e.rang) for e in Equipe.objects.classement()], [("Y", 1), ("X", 2), ("Z", 3)])

    def test_tied_teams_share_their_rank_and_are_sorted_by_name(self):
        Equipe.objects.create(nom="Bravo", ville="Nice")
        Equipe.objects.create(nom="alpha", ville="Nice")

        self.assertEqual([(e.nom, e.rang) for e in Equipe.objects.classement()], [("alpha", 1), ("Bravo", 1)])

    def test_standings_follow_a_corrected_score(self):
        cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        match = jouer(cavigal, 1, 0, antibes)

        match.buts_domicile, match.buts_exterieur = 0, 2
        match.save()

        self.assertEqual([e.nom for e in Equipe.objects.classement()], ["FC Antibes", "Cavigal"])
