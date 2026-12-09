import datetime

from django.test import TestCase
from django.urls import reverse

from apps.tournoi.models import Equipe, Joueur, Match, Poste

TIRET = "\N{EN DASH}"


class AccueilPageTests(TestCase):
    url = reverse("tournoi:accueil")

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        cls.antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        cls.cannes = Equipe.objects.create(nom="AS Cannes", ville="Cannes")
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=cls.nice)

    def jouer(self, domicile, exterieur, buts_domicile, buts_exterieur, date=None):
        return Match.objects.create(
            equipe_domicile=domicile,
            equipe_exterieur=exterieur,
            buts_domicile=buts_domicile,
            buts_exterieur=buts_exterieur,
            date=date,
        )

    def test_route_template_and_navigation(self):
        response = self.client.get(self.url)

        self.assertEqual(self.url, "/")
        self.assertTemplateUsed(response, "tournoi/accueil.html")
        self.assertContains(response, 'href="/" aria-current="page">Accueil</a>')

    def test_key_figures_and_progress(self):
        self.jouer(self.nice, self.antibes, 2, 1)
        Match.objects.create(equipe_domicile=self.cannes, equipe_exterieur=self.nice)

        response = self.client.get(self.url)

        self.assertEqual(response.context["nb_equipes"], 3)
        self.assertEqual(response.context["nb_joueurs"], 1)
        self.assertEqual(response.context["matchs"], {"total": 2, "joues": 1, "a_jouer": 1, "buts": 3})
        self.assertContains(response, "1 à jouer")
        self.assertContains(response, 'aria-label="Avancement des matchs" aria-valuenow="1"')

    def test_podium_keeps_only_teams_that_have_played(self):
        self.jouer(self.nice, self.antibes, 2, 1)

        response = self.client.get(self.url)

        self.assertEqual([e.nom for e in response.context["podium"]], ["Cavigal", "FC Antibes"])
        self.assertContains(response, "3 pts")
        self.assertContains(response, "0 pt<")

    def test_five_latest_results_latest_date_first(self):
        equipes = [Equipe.objects.create(nom=f"Équipe {i}", ville="Nice") for i in range(4)]
        jour = datetime.date(2026, 12, 1)
        for i, (a, b) in enumerate([(equipes[0], equipes[1]), (equipes[0], equipes[2]), (equipes[0], equipes[3])]):
            self.jouer(a, b, i, 0, jour + datetime.timedelta(days=i))
        self.jouer(equipes[1], equipes[2], 1, 1, jour + datetime.timedelta(days=9))
        self.jouer(equipes[1], equipes[3], 4, 2)  # without date: after the dated ones
        sans_date_ancien = self.jouer(equipes[2], equipes[3], 0, 3)

        resultats = self.client.get(self.url).context["derniers_resultats"]

        self.assertEqual(len(resultats), 5)
        self.assertEqual(resultats[0].date, jour + datetime.timedelta(days=9))
        self.assertNotIn(sans_date_ancien, resultats[:4])

    def test_result_shows_the_winner_in_bold_and_the_score(self):
        self.jouer(self.nice, self.antibes, 0, 2, datetime.date(2026, 12, 5))

        response = self.client.get(self.url)

        self.assertContains(response, '<span class="resultat__equipe fw-semibold">FC Antibes</span>')
        self.assertContains(response, f'<span class="visually-hidden">score </span>0 {TIRET} 2')
        self.assertContains(response, "5 décembre 2026")

    def test_messages_before_any_result(self):
        self.assertContains(self.client.get(self.url), "Aucun match programmé.")
        Match.objects.create(equipe_domicile=self.cannes, equipe_exterieur=self.nice)
        response = self.client.get(self.url)
        self.assertContains(response, "Aucun résultat pour l'instant.")
        self.assertContains(response, "Le podium apparaîtra après les premiers matchs joués.")

    def test_without_teams_invites_to_create_one(self):
        Joueur.objects.all().delete()
        Equipe.objects.all().delete()

        response = self.client.get(self.url)

        self.assertContains(response, "Le tournoi n'a pas encore d'équipe.")
        self.assertContains(response, 'href="/equipes/"')
        self.assertNotContains(response, "Voir le classement")

    def test_query_count_does_not_grow_with_the_tournament(self):
        self.jouer(self.nice, self.antibes, 2, 1)
        self.client.get(self.url)  # session
        with self.assertNumQueries(5):
            self.client.get(self.url)
        self.jouer(self.cannes, self.nice, 1, 1)
        with self.assertNumQueries(5):
            self.client.get(self.url)
