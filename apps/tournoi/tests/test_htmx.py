"""Lists updated without reloading the page (htmx, ADR 0006)."""

import json

from django.test import TestCase
from django.urls import reverse

from apps.tournoi.models import Equipe, Joueur, Poste

HTMX_LISTE = {"HX-Request": "true", "HX-Target": "liste"}


class ListeFragmentTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=cls.cavigal)
        Joueur.objects.create(nom="Jules Koundé", poste=Poste.DEFENSEUR)

    def test_full_page_includes_the_list_zone(self):
        for url in (reverse("tournoi:joueurs"), reverse("tournoi:equipes")):
            with self.subTest(url=url):
                response = self.client.get(url)

                self.assertTemplateUsed(response, "base.html")
                self.assertContains(response, 'id="liste" tabindex="-1" hx-boost="true" hx-target="#liste"')

    def test_htmx_gets_the_players_list_alone(self):
        response = self.client.get(reverse("tournoi:joueurs"), {"poste": Poste.GARDIEN}, headers=HTMX_LISTE)

        self.assertTemplateUsed(response, "tournoi/_joueurs_liste.html")
        self.assertTemplateNotUsed(response, "base.html")
        self.assertContains(response, "Hugo Lloris")
        self.assertNotContains(response, "Jules Koundé")
        self.assertContains(
            response, '<p class="small text-body-secondary mb-0 tabular" data-annonce>1 joueur trouvé</p>'
        )
        self.assertNotContains(response, "<html")

    def test_htmx_gets_the_teams_list_alone(self):
        response = self.client.get(reverse("tournoi:equipes"), {"q": "cav"}, headers=HTMX_LISTE)

        self.assertTemplateUsed(response, "tournoi/_equipes_liste.html")
        self.assertTemplateNotUsed(response, "base.html")
        self.assertContains(response, "Cavigal")

    def test_other_htmx_targets_and_history_restores_get_the_full_page(self):
        autres = (
            {"HX-Request": "true", "HX-Target": "contenu"},
            {**HTMX_LISTE, "HX-History-Restore-Request": "true"},
        )
        for headers in autres:
            with self.subTest(headers=headers):
                response = self.client.get(reverse("tournoi:joueurs"), headers=headers)

                self.assertTemplateUsed(response, "base.html")

    def test_pages_vary_on_htmx(self):
        response = self.client.get(reverse("tournoi:joueurs"))

        self.assertIn("HX-Request", response["Vary"])

    def test_team_change_comes_back_as_the_updated_list_with_a_notification(self):
        joueur = Joueur.objects.get(nom="Jules Koundé")

        response = self.client.post(
            reverse("tournoi:joueur-equipe", args=[joueur.pk]),
            {"equipe": self.cavigal.pk, "retour": f"poste={Poste.DEFENSEUR}"},
            headers=HTMX_LISTE,
            follow=True,
        )

        self.assertTemplateUsed(response, "tournoi/_joueurs_liste.html")
        self.assertTemplateNotUsed(response, "base.html")
        self.assertContains(response, f'<tr id="joueur-{joueur.pk}">')
        self.assertEqual(
            json.loads(response["HX-Trigger"]),
            {"toaster": {"messages": [{"texte": "Jules Koundé affecté à Cavigal.", "niveau": "success"}]}},
        )

    def test_refused_change_is_notified_as_an_error(self):
        joueur = Joueur.objects.get(nom="Jules Koundé")

        response = self.client.post(
            reverse("tournoi:joueur-equipe", args=[joueur.pk]), {"equipe": 999}, headers=HTMX_LISTE, follow=True
        )

        (notification,) = json.loads(response["HX-Trigger"])["toaster"]["messages"]
        self.assertEqual(notification["niveau"], "danger")

    def test_redirect_keeps_its_messages_for_the_next_page(self):
        joueur = Joueur.objects.get(nom="Jules Koundé")

        response = self.client.post(
            reverse("tournoi:joueur-equipe", args=[joueur.pk]), {"equipe": self.cavigal.pk}, headers=HTMX_LISTE
        )

        self.assertEqual(response.status_code, 302)
        self.assertNotIn("HX-Trigger", response)
        self.assertContains(self.client.get(reverse("tournoi:joueurs")), "Jules Koundé affecté à Cavigal.")

    def test_without_messages_there_is_no_trigger(self):
        response = self.client.get(reverse("tournoi:joueurs"), headers=HTMX_LISTE)

        self.assertNotIn("HX-Trigger", response)

    def test_without_htmx_messages_stay_in_the_page(self):
        joueur = Joueur.objects.get(nom="Jules Koundé")

        response = self.client.post(
            reverse("tournoi:joueur-equipe", args=[joueur.pk]), {"equipe": self.cavigal.pk}, follow=True
        )

        self.assertNotIn("HX-Trigger", response)
        self.assertContains(response, "Jules Koundé affecté à Cavigal.")

    def test_team_menu_does_not_change_the_address(self):
        response = self.client.get(reverse("tournoi:joueurs"))

        self.assertContains(response, 'class="dropdown-menu dropdown-menu-end scroll-shadow-y" hx-push-url="false"')
