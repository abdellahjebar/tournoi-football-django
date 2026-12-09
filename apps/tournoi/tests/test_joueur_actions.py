from unittest import mock

from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse

from apps.tournoi.models import But, Equipe, Joueur, Match, Poste
from apps.tournoi.views import _suppression_joueur


class JoueurActionsFixture:
    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        cls.joueur = Joueur.objects.create(nom="Hugo Lambert", poste=Poste.GARDIEN, equipe=cls.nice)

    def buteur(self, buts=1):
        match = Match.objects.create(
            equipe_domicile=self.nice, equipe_exterieur=self.monaco, buts_domicile=buts, buts_exterieur=0
        )
        for minute in range(1, buts + 1):
            But.objects.create(match=match, joueur=self.joueur, minute=minute)


class MenuActionsTests(JoueurActionsFixture, TestCase):
    def test_each_row_has_edit_and_delete_links_keeping_the_filters(self):
        response = self.client.get("/joueurs/?poste=gardien&page=1")
        pk = self.joueur.pk

        self.assertContains(response, "Actions pour Hugo Lambert")
        self.assertContains(response, f'href="/joueurs/{pk}/modifier/?retour=poste%3Dgardien%26page%3D1"')
        self.assertContains(response, f'href="/joueurs/{pk}/supprimer/?retour=poste%3Dgardien%26page%3D1"')
        self.assertContains(response, 'data-confirm-retour="poste=gardien&amp;page=1"')

    def test_the_delete_link_carries_the_dialog_text(self):
        response = self.client.get("/joueurs/")

        self.assertContains(response, 'data-bs-target="#confirmation"')
        self.assertContains(response, 'data-confirm-titre="Supprimer Hugo Lambert ?"')
        self.assertContains(response, f'data-confirm-action="/joueurs/{self.joueur.pk}/supprimer/"')
        self.assertContains(response, 'id="confirmation"')
        self.assertContains(response, "data-confirm-retour", count=2)  # the link, and the dialog's hidden field

    def test_a_scorer_gets_an_explanation_without_action(self):
        self.buteur(2)

        response = self.client.get("/joueurs/")

        self.assertContains(response, 'data-confirm-titre="Suppression impossible"')
        self.assertContains(response, "Hugo Lambert a marqué 2 buts : un buteur ne peut pas être supprimé.")
        self.assertContains(response, 'data-confirm-action=""')

    def test_without_filters_the_links_have_no_return(self):
        response = self.client.get("/joueurs/")

        self.assertContains(response, f'href="/joueurs/{self.joueur.pk}/modifier/"')

    def test_the_list_alone_keeps_the_menu_and_the_page_keeps_one_dialog(self):
        response = self.client.get("/joueurs/", headers={"HX-Request": "true", "HX-Target": "liste"})

        self.assertContains(response, "Actions pour Hugo Lambert")
        self.assertNotContains(response, 'id="confirmation"')


class SuppressionTexteTests(JoueurActionsFixture, TestCase):
    def test_a_captain_leaves_the_team_without_captain(self):
        self.nice.capitaine = self.joueur
        self.nice.save()
        joueur = Joueur.objects.select_related("equipe").get(pk=self.joueur.pk)

        texte = _suppression_joueur(joueur, 0)

        self.assertTrue(texte["possible"])
        self.assertEqual(texte["texte"], "OGC Nice n'aura plus de capitaine. Cette action est définitive.")

    def test_a_player_without_team(self):
        joueur = Joueur(nom="Paul Ferri", poste=Poste.MILIEU)

        self.assertEqual(_suppression_joueur(joueur, 0)["texte"], "Cette action est définitive.")

    def test_one_goal_is_singular(self):
        self.assertEqual(
            _suppression_joueur(self.joueur, 1)["texte"],
            "Hugo Lambert a marqué 1 but : un buteur ne peut pas être supprimé.",
        )


class ModificationTests(JoueurActionsFixture, TestCase):
    def setUp(self):
        self.url = reverse("tournoi:joueur-modifier", args=[self.joueur.pk])

    def test_route(self):
        self.assertEqual(self.url, f"/joueurs/{self.joueur.pk}/modifier/")

    def test_page_shows_the_filled_form_and_the_way_back(self):
        response = self.client.get(f"{self.url}?retour=poste%3Dgardien")

        self.assertContains(response, "Modifier le joueur")
        self.assertContains(response, 'value="Hugo Lambert"')
        self.assertContains(response, '<input type="hidden" name="retour" value="poste=gardien">', html=True)
        self.assertContains(response, 'href="/joueurs/?poste=gardien"')

    def test_valid_form_saves_and_returns_to_the_same_list_page(self):
        donnees = {"nom": "Hugo Lambert", "poste": Poste.DEFENSEUR, "equipe": self.monaco.pk, "retour": "q=hugo"}

        response = self.client.post(self.url, donnees, follow=True)

        self.assertRedirects(response, "/joueurs/?q=hugo")
        self.assertContains(response, "Joueur « Hugo Lambert » modifié.")
        self.joueur.refresh_from_db()
        self.assertEqual((self.joueur.poste, self.joueur.equipe), (Poste.DEFENSEUR, self.monaco))

    def test_invalid_form_keeps_the_current_name_in_the_title(self):
        response = self.client.post(self.url, {"nom": "", "poste": Poste.GARDIEN, "equipe": ""})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<title>Modifier Hugo Lambert · Tournoi Football</title>", html=True)

    def test_team_filled_meanwhile_is_reported_on_the_form(self):
        erreur = ValidationError({"equipe": "AS Monaco compte déjà 11 joueurs, le maximum pour une équipe."})
        donnees = {"nom": "Hugo Lambert", "poste": Poste.GARDIEN, "equipe": self.monaco.pk}

        with mock.patch.object(Joueur, "save", side_effect=erreur):
            response = self.client.post(self.url, donnees)

        self.assertContains(response, "compte déjà 11 joueurs")

    def test_unknown_player_is_not_found(self):
        self.assertEqual(self.client.get(reverse("tournoi:joueur-modifier", args=[999999])).status_code, 404)


class SuppressionTests(JoueurActionsFixture, TestCase):
    def setUp(self):
        self.url = reverse("tournoi:joueur-supprimer", args=[self.joueur.pk])

    def test_route(self):
        self.assertEqual(self.url, f"/joueurs/{self.joueur.pk}/supprimer/")

    def test_confirmation_page_without_javascript(self):
        response = self.client.get(f"{self.url}?retour=page%3D2")

        self.assertContains(response, "Supprimer Hugo Lambert ?")
        self.assertContains(response, '<input type="hidden" name="retour" value="page=2">', html=True)
        self.assertContains(response, 'href="/joueurs/?page=2"')

    def test_deletes_and_returns_to_the_same_list_page(self):
        response = self.client.post(self.url, {"retour": "poste=gardien&next=https://exemple.org/"}, follow=True)

        self.assertRedirects(response, "/joueurs/?poste=gardien")
        self.assertContains(response, "Joueur « Hugo Lambert » supprimé.")
        self.assertFalse(Joueur.objects.filter(pk=self.joueur.pk).exists())

    def test_a_deleted_captain_leaves_the_team_without_captain(self):
        self.nice.capitaine = self.joueur
        self.nice.save()

        self.client.post(self.url)

        self.nice.refresh_from_db()
        self.assertIsNone(self.nice.capitaine)

    def test_a_scorer_page_explains_without_a_form(self):
        self.buteur()

        response = self.client.get(self.url)

        self.assertContains(response, "Suppression impossible")
        self.assertContains(response, "Retour à la liste")
        self.assertNotContains(response, 'class="btn btn-danger"')

    def test_a_scorer_is_refused_with_a_message(self):
        self.buteur()

        response = self.client.post(self.url, follow=True)

        self.assertRedirects(response, "/joueurs/")
        self.assertContains(response, "Suppression impossible : 1 but en dépend.")
        self.assertTrue(Joueur.objects.filter(pk=self.joueur.pk).exists())

    def test_protected_error_raised_meanwhile_is_reported(self):
        erreur = ProtectedError("protégé", set())

        with mock.patch.object(Joueur, "delete", side_effect=erreur):
            response = self.client.post(self.url, follow=True)

        self.assertContains(response, "toaster__item--danger")

    def test_unknown_player_is_not_found(self):
        self.assertEqual(self.client.post(reverse("tournoi:joueur-supprimer", args=[999999])).status_code, 404)
