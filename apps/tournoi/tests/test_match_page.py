from unittest import mock

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from apps.tournoi.forms import ButForm
from apps.tournoi.models import But, Equipe, Joueur, Match, Poste
from apps.tournoi.views import TIRET, _rangs


class MatchFixture:
    """OGC Nice 2 - 1 AS Monaco, with a player in each team, one more in Nice and one in another team."""

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        cls.cannes = Equipe.objects.create(nom="AS Cannes", ville="Cannes")
        cls.nicois = Joueur.objects.create(nom="Théo Marchetti", poste=Poste.ATTAQUANT, equipe=cls.nice)
        cls.nicois2 = Joueur.objects.create(nom="Alan Rossi", poste=Poste.MILIEU, equipe=cls.nice)
        cls.monegasque = Joueur.objects.create(nom="Enzo Ravel", poste=Poste.ATTAQUANT, equipe=cls.monaco)
        cls.cannois = Joueur.objects.create(nom="Paul Ferri", poste=Poste.MILIEU, equipe=cls.cannes)
        cls.match = Match.objects.create(
            equipe_domicile=cls.nice, equipe_exterieur=cls.monaco, buts_domicile=2, buts_exterieur=1
        )

    def marquer(self, joueur, minute=10, match=None):
        return But.objects.create(match=match or self.match, joueur=joueur, minute=minute)


class ButFormTests(MatchFixture, TestCase):
    def test_only_players_of_both_teams_home_first(self):
        form = ButForm(match=self.match)

        self.assertEqual(list(form.fields["joueur"].queryset), [self.nicois2, self.nicois, self.monegasque])

    def test_options_carry_name_and_team(self):
        html = str(ButForm(match=self.match)["joueur"])

        self.assertIn("Théo Marchetti (OGC Nice)", html)
        self.assertIn('data-libelle="Théo Marchetti" data-meta="OGC Nice"', html)
        self.assertIn("Choisir le buteur", html)

    def test_a_player_of_another_team_is_refused(self):
        form = ButForm({"joueur": self.cannois.pk, "minute": 5}, match=self.match)

        self.assertFalse(form.is_valid())
        self.assertIn("joueur", form.errors)


class MatchPageTests(MatchFixture, TestCase):
    def setUp(self):
        self.url = reverse("tournoi:match", args=[self.match.pk])

    def test_route(self):
        self.assertEqual(self.url, f"/matchs/{self.match.pk}/")

    def test_header_scorers_and_edit_form(self):
        self.marquer(self.monegasque, 30)
        self.marquer(self.nicois, 12)

        response = self.client.get(self.url)

        self.assertContains(response, f"<title>OGC Nice{TIRET}AS Monaco · Matchs · Tournoi Football</title>", html=True)
        self.assertContains(response, f"OGC Nice 2{TIRET}1 AS Monaco")
        self.assertContains(response, "Date à fixer · Joué")
        self.assertContains(response, "OGC Nice : 1 sur 2")
        self.assertContains(response, "AS Monaco : 1 sur 1")
        contenu = response.content.decode()
        self.assertLess(contenu.index("12<sup>e</sup>"), contenu.index("30<sup>e</sup>"))
        self.assertContains(response, "Ajouter le but")
        self.assertContains(response, 'name="buts_domicile"')
        self.assertContains(response, 'data-bs-target="#supprimer-match"')
        self.assertContains(response, f"Supprimer le match OGC Nice{TIRET}AS Monaco ?")
        self.assertContains(response, "Son score sortira du classement. Ses 2 buts saisis seront supprimés aussi.")

    def test_every_goal_has_its_scorer(self):
        self.marquer(self.nicois, 12)
        self.marquer(self.nicois2, 40)
        self.marquer(self.monegasque, 30)

        response = self.client.get(self.url)

        self.assertContains(response, "Chaque but a son buteur.")
        self.assertNotContains(response, "Ajouter le but")

    def test_a_goalless_draw(self):
        self.match.buts_domicile = self.match.buts_exterieur = 0
        self.match.save()

        self.assertContains(self.client.get(self.url), "Aucun but dans ce match.")

    def test_a_match_to_play(self):
        match = Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.cannes)

        response = self.client.get(reverse("tournoi:match", args=[match.pk]))

        self.assertContains(response, f"OGC Nice{TIRET}AS Cannes")
        self.assertContains(response, "Date à fixer · À jouer")
        self.assertContains(response, "Saisissez d&#x27;abord le score du match")
        self.assertContains(response, "Cette action est définitive.")

    def test_edit_saves_and_stays_on_the_page(self):
        donnees = {
            "equipe_domicile": self.nice.pk,
            "equipe_exterieur": self.monaco.pk,
            "date": "2027-03-12",
            "buts_domicile": 3,
            "buts_exterieur": 1,
        }

        response = self.client.post(self.url, donnees, follow=True)

        self.assertRedirects(response, self.url)
        self.assertContains(response, f"Match modifié : OGC Nice 3{TIRET}1 AS Monaco.")
        self.assertContains(response, "12 mars 2027 · Joué")

    def test_rejected_edit_keeps_the_header(self):
        self.marquer(self.nicois, 12)
        self.marquer(self.nicois2, 40)
        donnees = {"equipe_domicile": self.nice.pk, "equipe_exterieur": self.monaco.pk, "buts_domicile": 1}

        response = self.client.post(self.url, {**donnees, "buts_exterieur": 1})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "le score ne peut pas être inférieur")
        self.assertContains(response, f"OGC Nice 2{TIRET}1 AS Monaco")

    def test_pair_created_meanwhile_is_reported_on_the_form(self):
        erreur = ValidationError({"equipe_exterieur": "Ces deux équipes ont déjà un match."})
        donnees = {"equipe_domicile": self.nice.pk, "equipe_exterieur": self.monaco.pk}

        with mock.patch.object(Match, "save", side_effect=erreur):
            response = self.client.post(self.url, {**donnees, "buts_domicile": 2, "buts_exterieur": 1})

        self.assertContains(response, "ont déjà un match")

    def test_unknown_match_is_not_found(self):
        self.assertEqual(self.client.get(reverse("tournoi:match", args=[999999])).status_code, 404)


class ButAjoutTests(MatchFixture, TestCase):
    def setUp(self):
        self.url = reverse("tournoi:match-but", args=[self.match.pk])
        self.page = reverse("tournoi:match", args=[self.match.pk])

    def test_route(self):
        self.assertEqual(self.url, f"/matchs/{self.match.pk}/buts/")

    def test_adds_the_goal_and_returns_to_the_match(self):
        response = self.client.post(self.url, {"joueur": self.nicois.pk, "minute": 12}, follow=True)

        self.assertRedirects(response, self.page)
        self.assertContains(response, "But de Théo Marchetti (12e) ajouté.")
        but = self.match.buts.get()
        self.assertEqual((but.joueur, but.equipe, but.minute), (self.nicois, self.nice, 12))

    def test_a_team_with_all_its_scorers_is_refused(self):
        self.marquer(self.monegasque)

        response = self.client.post(self.url, {"joueur": self.monegasque.pk, "minute": 50}, follow=True)

        self.assertContains(response, "Les 1 but de AS Monaco ont déjà leur buteur.")
        self.assertEqual(self.match.buts.count(), 1)

    def test_invalid_minute_is_refused(self):
        response = self.client.post(self.url, {"joueur": self.nicois.pk, "minute": 200}, follow=True)

        self.assertContains(response, "toaster__item--danger")
        self.assertFalse(self.match.buts.exists())

    def test_goal_filled_meanwhile_is_refused_with_a_message(self):
        erreur = ValidationError({"joueur": "Les 2 buts de OGC Nice ont déjà leur buteur."})

        with mock.patch.object(But, "save", side_effect=erreur):
            response = self.client.post(self.url, {"joueur": self.nicois.pk, "minute": 12}, follow=True)

        self.assertContains(response, "ont déjà leur buteur")

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)


class ButSuppressionTests(MatchFixture, TestCase):
    def test_removes_the_goal_and_returns_to_the_match(self):
        but = self.marquer(self.nicois, 12)
        url = reverse("tournoi:match-but-supprimer", args=[self.match.pk, but.pk])

        response = self.client.post(url, follow=True)

        self.assertRedirects(response, reverse("tournoi:match", args=[self.match.pk]))
        self.assertContains(response, "But de Théo Marchetti (12e) retiré.")
        self.assertFalse(But.objects.exists())

    def test_a_goal_of_another_match_is_not_found(self):
        autre = Match.objects.create(
            equipe_domicile=self.nice, equipe_exterieur=self.cannes, buts_domicile=1, buts_exterieur=0
        )
        but = self.marquer(self.nicois, 5, match=autre)
        url = reverse("tournoi:match-but-supprimer", args=[self.match.pk, but.pk])

        self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(But.objects.exists())


class MatchSuppressionTests(MatchFixture, TestCase):
    def setUp(self):
        self.url = reverse("tournoi:match-supprimer", args=[self.match.pk])

    def test_route(self):
        self.assertEqual(self.url, f"/matchs/{self.match.pk}/supprimer/")

    def test_confirmation_page_without_javascript(self):
        response = self.client.get(f"{self.url}?retour=statut%3Djoues")

        self.assertContains(response, f"Supprimer le match OGC Nice{TIRET}AS Monaco ?")
        self.assertContains(response, '<input type="hidden" name="retour" value="statut=joues">', html=True)
        self.assertContains(response, f'href="/matchs/{self.match.pk}/"')

    def test_deletes_with_its_goals_and_returns_to_the_same_list_page(self):
        self.marquer(self.nicois)

        response = self.client.post(self.url, {"retour": "statut=joues&q=x"}, follow=True)

        self.assertRedirects(response, "/matchs/?statut=joues")
        self.assertContains(response, f"Match supprimé : OGC Nice 2{TIRET}1 AS Monaco.")
        self.assertFalse(Match.objects.exists())
        self.assertFalse(But.objects.exists())


class MatchListeActionsTests(MatchFixture, TestCase):
    def test_each_row_has_a_menu_and_the_page_one_dialog(self):
        self.marquer(self.nicois)

        response = self.client.get("/matchs/?statut=joues")
        pk = self.match.pk

        self.assertContains(response, "Actions pour le match OGC Nice contre AS Monaco")
        self.assertContains(response, f'href="/matchs/{pk}/"')
        self.assertContains(response, f'href="/matchs/{pk}/supprimer/?retour=statut%3Djoues"')
        self.assertContains(response, "Son score sortira du classement. Son but saisi sera supprimé aussi.")
        self.assertContains(response, 'id="confirmation"')

    def test_the_team_page_links_each_match(self):
        response = self.client.get(reverse("tournoi:equipe", args=[self.nice.pk]))

        self.assertContains(response, f'href="/matchs/{self.match.pk}/"')


class ButeursClassementTests(MatchFixture, TestCase):
    def test_scorers_under_the_standings_with_shared_ranks(self):
        self.marquer(self.nicois, 10)
        self.marquer(self.nicois, 20)
        self.marquer(self.monegasque, 30)
        self.cannois_match = Match.objects.create(
            equipe_domicile=self.cannes, equipe_exterieur=self.nice, buts_domicile=1, buts_exterieur=0
        )
        self.marquer(self.cannois, 5, match=self.cannois_match)

        response = self.client.get(reverse("tournoi:classement"))

        self.assertContains(response, "Meilleurs buteurs")
        rangs = [(joueur.nom, joueur.rang, joueur.nb_buts) for joueur in response.context["buteurs"]]
        self.assertEqual(rangs, [("Théo Marchetti", 1, 2), ("Enzo Ravel", 2, 1), ("Paul Ferri", 2, 1)])

    def test_a_scorer_without_team(self):
        self.marquer(self.nicois)
        Joueur.objects.filter(pk=self.nicois.pk).update(equipe=None)

        self.assertContains(self.client.get(reverse("tournoi:classement")), "Sans équipe")

    def test_empty_state(self):
        self.assertContains(self.client.get(reverse("tournoi:classement")), "Aucun buteur pour l'instant.")

    def test_ranks_follow_the_number_of_goals(self):
        buteurs = [Joueur(nom=nom) for nom in "ABCD"]
        for joueur, buts in zip(buteurs, (3, 2, 2, 1), strict=True):
            joueur.nb_buts = buts

        self.assertEqual([joueur.rang for joueur in _rangs(buteurs)], [1, 2, 2, 4])
