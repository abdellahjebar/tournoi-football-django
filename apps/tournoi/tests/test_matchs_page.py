import datetime
import json
from unittest import mock

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.tournoi.forms import MatchForm
from apps.tournoi.models import MATCH_DEJA_PROGRAMME, Equipe, Match

HTMX_LISTE = {"HX-Request": "true", "HX-Target": "liste"}


class MatchFormTests(TestCase):
    def test_teams_are_dropdowns_with_a_prompt_and_the_date_is_native(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")
        form = MatchForm()

        self.assertIn('<option value="" selected>Choisir une équipe</option>', str(form["equipe_domicile"]))
        self.assertIn('type="date"', str(form["date"]))
        self.assertEqual(form.fields["equipe_exterieur"].label, "Extérieur")

    def test_same_pair_is_refused_on_the_away_team(self):
        nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        Match.objects.create(equipe_domicile=nice, equipe_exterieur=antibes)

        form = MatchForm({"equipe_domicile": antibes.pk, "equipe_exterieur": nice.pk})

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors["equipe_exterieur"], [MATCH_DEJA_PROGRAMME])


class MatchsPageTests(TestCase):
    url = reverse("tournoi:matchs")

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        cls.antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        cls.cannes = Equipe.objects.create(nom="AS Cannes", ville="Cannes")
        cls.joue = Match.objects.create(
            equipe_domicile=cls.nice,
            equipe_exterieur=cls.antibes,
            buts_domicile=2,
            buts_exterieur=1,
            date=datetime.date(2026, 12, 5),
        )
        cls.a_jouer = Match.objects.create(equipe_domicile=cls.cannes, equipe_exterieur=cls.nice)

    def test_route_and_navigation(self):
        response = self.client.get(self.url)

        self.assertEqual(self.url, "/matchs/")
        self.assertContains(response, 'href="/matchs/" aria-current="page">Matchs</a>')

    def test_rows_show_date_teams_and_score_form(self):
        response = self.client.get(self.url)

        self.assertContains(response, "5 décembre 2026")
        self.assertContains(response, "À fixer")
        self.assertContains(response, f'<tr id="match-{self.joue.pk}">')
        self.assertContains(response, f'action="/matchs/{self.joue.pk}/score/"')
        self.assertContains(response, 'name="buts_domicile" min="0" max="99" inputmode="numeric" value="2"')
        self.assertContains(response, 'aria-label="Buts de Cavigal"')
        self.assertContains(response, '<td class="text-end fw-semibold">Cavigal</td>')

    def test_filter_by_state(self):
        joues = self.client.get(self.url, {"statut": "joues"}).context["page_obj"].object_list
        a_jouer = self.client.get(self.url, {"statut": "a-jouer"}).context["page_obj"].object_list
        inconnu = self.client.get(self.url, {"statut": "autre"}).context["page_obj"].object_list

        self.assertEqual(list(joues), [self.joue])
        self.assertEqual(list(a_jouer), [self.a_jouer])
        self.assertEqual(len(inconnu), 2)

    def test_filter_by_team_home_or_away(self):
        response = self.client.get(self.url, {"equipe": self.antibes.pk})

        self.assertEqual(list(response.context["page_obj"].object_list), [self.joue])
        self.assertContains(response, f'<option value="{self.antibes.pk}" selected>FC Antibes</option>')
        self.assertContains(response, "1 match trouvé")

    def test_unknown_team_filter_is_ignored(self):
        response = self.client.get(self.url, {"equipe": "abc", "q": "ignoré"})

        self.assertEqual(len(response.context["page_obj"].object_list), 2)
        self.assertFalse(response.context["filtre_actif"])

    def test_team_filter_updates_the_list_alone_and_the_address(self):
        response = self.client.get(self.url, {"equipe": self.cannes.pk}, headers=HTMX_LISTE)

        self.assertTemplateUsed(response, "tournoi/_matchs_liste.html")
        self.assertTemplateNotUsed(response, "base.html")
        self.assertContains(response, 'hx-trigger="change" hx-push-url="true"')

    def test_query_count_does_not_grow_with_matches(self):
        self.client.get(self.url)  # session and messages
        with self.assertNumQueries(5):
            self.client.get(self.url)
        Match.objects.create(equipe_domicile=self.antibes, equipe_exterieur=self.cannes)
        with self.assertNumQueries(5):
            self.client.get(self.url)

    def test_empty_states(self):
        Match.objects.all().delete()

        self.assertContains(self.client.get(self.url), "Aucun match pour l'instant.")
        self.assertContains(self.client.get(self.url, {"statut": "joues"}), "Aucun match ne correspond à ces filtres.")

    def test_valid_form_adds_the_match(self):
        response = self.client.post(
            self.url, {"equipe_domicile": self.antibes.pk, "equipe_exterieur": self.cannes.pk}, follow=True
        )

        self.assertTrue(Match.objects.filter(equipe_domicile=self.antibes, equipe_exterieur=self.cannes).exists())
        self.assertContains(response, "Match FC Antibes - AS Cannes ajouté.")

    def test_invalid_form_is_shown_again(self):
        response = self.client.post(self.url, {"equipe_domicile": self.nice.pk, "equipe_exterieur": self.nice.pk})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "is-invalid")

    def test_pair_created_meanwhile_is_reported_on_the_form(self):
        erreur = ValidationError({"equipe_exterieur": MATCH_DEJA_PROGRAMME})

        with mock.patch.object(Match, "save", side_effect=erreur):
            response = self.client.post(
                self.url, {"equipe_domicile": self.antibes.pk, "equipe_exterieur": self.cannes.pk}
            )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, MATCH_DEJA_PROGRAMME)


class MatchScoreTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        cls.match = Match.objects.create(equipe_domicile=nice, equipe_exterieur=antibes)

    def setUp(self):
        self.url = reverse("tournoi:match-score", args=[self.match.pk])

    def test_saves_the_score_and_returns_to_the_same_list_page(self):
        response = self.client.post(
            self.url, {"buts_domicile": 3, "buts_exterieur": 0, "retour": "statut=a-jouer&page=2&next=//ailleurs"}
        )

        self.assertRedirects(response, "/matchs/?statut=a-jouer&page=2", fetch_redirect_response=False)
        self.match.refresh_from_db()
        self.assertEqual((self.match.buts_domicile, self.match.buts_exterieur), (3, 0))
        self.assertContains(self.client.get("/matchs/"), "Score enregistré : Cavigal 3 - 0 FC Antibes.")

    def test_empty_score_puts_the_match_back_to_play(self):
        Match.objects.filter(pk=self.match.pk).update(buts_domicile=1, buts_exterieur=1)

        response = self.client.post(self.url, {"buts_domicile": "", "buts_exterieur": ""}, follow=True)

        self.match.refresh_from_db()
        self.assertFalse(self.match.joue)
        self.assertContains(response, "Score effacé : Cavigal - FC Antibes est à jouer.")

    def test_incomplete_or_negative_score_is_refused(self):
        for donnees in ({"buts_domicile": 2, "buts_exterieur": ""}, {"buts_domicile": -1, "buts_exterieur": 0}):
            with self.subTest(donnees=donnees):
                response = self.client.post(self.url, donnees, follow=True)

                self.assertContains(response, "toaster__item--danger")
                self.match.refresh_from_db()
                self.assertFalse(self.match.joue)

    def test_with_htmx_the_updated_list_comes_back(self):
        response = self.client.post(
            self.url, {"buts_domicile": 1, "buts_exterieur": 2}, headers=HTMX_LISTE, follow=True
        )

        self.assertTemplateUsed(response, "tournoi/_matchs_liste.html")
        (notification,) = json.loads(response["HX-Trigger"])["toaster"]["messages"]
        self.assertEqual(notification["texte"], "Score enregistré : Cavigal 1 - 2 FC Antibes.")

    def test_unknown_match_and_get(self):
        self.assertEqual(self.client.post(reverse("tournoi:match-score", args=[999999])).status_code, 404)
        self.assertEqual(self.client.get(self.url).status_code, 405)


class CalendrierTests(TestCase):
    url = reverse("tournoi:calendrier")

    def test_adds_every_pair_once(self):
        for nom in ("Cavigal", "FC Antibes", "AS Cannes"):
            Equipe.objects.create(nom=nom, ville="Nice")

        response = self.client.post(self.url, follow=True)

        self.assertRedirects(response, "/matchs/")
        self.assertEqual(Match.objects.count(), 3)
        self.assertContains(response, "3 matchs ajoutés au calendrier.")
        self.assertContains(self.client.post(self.url, follow=True), "toutes les rencontres sont déjà programmées")

    def test_one_match_is_singular(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")
        Equipe.objects.create(nom="FC Antibes", ville="Antibes")

        self.assertContains(self.client.post(self.url, follow=True), "1 match ajouté au calendrier.")

    def test_needs_two_teams(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")

        response = self.client.post(self.url, follow=True)

        self.assertContains(response, "Il faut au moins deux équipes")
        self.assertContains(response, "toaster__item--warning")

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
