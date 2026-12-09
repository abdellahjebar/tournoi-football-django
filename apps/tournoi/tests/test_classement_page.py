from django.test import SimpleTestCase, TestCase
from django.urls import reverse

from apps.core.templatetags.ui import signe
from apps.tournoi.models import Equipe, Match

MOINS = "\N{MINUS SIGN}"


class SigneFilterTests(SimpleTestCase):
    def test_positive_zero_and_negative(self):
        self.assertEqual(signe(3), "+3")
        self.assertEqual(signe(0), "0")
        self.assertEqual(signe(-2), f"{MOINS}2")


class ClassementPageTests(TestCase):
    url = reverse("tournoi:classement")

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        cls.antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        cls.cannes = Equipe.objects.create(nom="AS Cannes", ville="Cannes")
        cls.grasse = Equipe.objects.create(nom="Grasse FC", ville="Grasse")

    def jouer(self, domicile, exterieur, buts_domicile, buts_exterieur):
        Match.objects.create(
            equipe_domicile=domicile,
            equipe_exterieur=exterieur,
            buts_domicile=buts_domicile,
            buts_exterieur=buts_exterieur,
        )

    def test_route_navigation_and_rule(self):
        response = self.client.get(self.url)

        self.assertEqual(self.url, "/classement/")
        self.assertContains(response, 'href="/classement/" aria-current="page">Classement</a>')
        self.assertContains(response, "Victoire 3 points, match nul 1, défaite 0.")

    def test_sorted_by_points_then_goals_scored(self):
        self.jouer(self.nice, self.antibes, 1, 0)
        self.jouer(self.cannes, self.grasse, 3, 0)

        classement = self.client.get(self.url).context["classement"]

        self.assertEqual([e.nom for e in classement], ["AS Cannes", "Cavigal", "FC Antibes", "Grasse FC"])
        # FC Antibes and Grasse FC have neither points nor goals: they share third place, by name.
        self.assertEqual([e.rang for e in classement], [1, 2, 3, 3])

    def test_row_shows_stats_signed_difference_and_podium(self):
        self.jouer(self.nice, self.antibes, 2, 1)

        response = self.client.get(self.url)

        self.assertContains(response, '<span class="rang rang--podium">1</span>')
        self.assertContains(response, '<td class="text-end text-nowrap">+1</td>')
        self.assertContains(response, f'<td class="text-end text-nowrap">{MOINS}1</td>')
        # Teams that have not played share a rank but are not on the podium.
        self.assertContains(response, '<span class="rang">3</span>', count=2)

    def test_abbreviations_are_spelled_out_for_screen_readers_and_in_the_legend(self):
        response = self.client.get(self.url)

        self.assertContains(
            response,
            '<abbr title="Buts marqués"><span aria-hidden="true">BP</span>'
            '<span class="visually-hidden">Buts marqués</span></abbr>',
        )
        self.assertContains(response, '<strong class="fw-semibold">Diff</strong> différence de buts')

    def test_note_until_a_match_is_played(self):
        self.assertContains(self.client.get(self.url), "Aucun match joué pour l'instant")
        self.jouer(self.nice, self.antibes, 0, 0)
        self.assertNotContains(self.client.get(self.url), "Aucun match joué")

    def test_one_query_for_the_standings_and_one_for_the_scorers(self):
        self.jouer(self.nice, self.antibes, 2, 1)
        self.client.get(self.url)  # session
        with self.assertNumQueries(2):
            self.client.get(self.url)

    def test_without_teams(self):
        Equipe.objects.all().delete()

        response = self.client.get(self.url)

        self.assertContains(response, "Aucune équipe pour l'instant.")
        self.assertContains(response, 'href="/equipes/"')
