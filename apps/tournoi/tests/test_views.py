from django.test import TestCase
from django.urls import resolve, reverse

from apps.tournoi.models import NOM_EQUIPE_DEJA_PRIS, Equipe, Joueur, Poste
from apps.tournoi.views import EquipeListCreateView


class EquipesPageTests(TestCase):
    url = "/equipes/"

    def test_route(self):
        self.assertEqual(reverse("tournoi:equipes"), self.url)
        self.assertIs(resolve(self.url).func.view_class, EquipeListCreateView)

    def test_lists_the_teams_with_the_creation_form(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")

        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tournoi/equipes.html")
        self.assertContains(response, "Cavigal")
        self.assertContains(response, '<span class="avatar" aria-hidden="true">CA</span>', html=True)
        self.assertContains(response, 'name="nom"')

    def test_squad_size_is_shown_with_a_meter(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        Joueur.objects.bulk_create(Joueur(nom=f"J{i}", poste=Poste.MILIEU, equipe=equipe) for i in range(8))

        # Session-free GET: page count, page rows with their squad size.
        with self.assertNumQueries(2):
            response = self.client.get(self.url)

        self.assertContains(response, 'role="meter" aria-label="Effectif de Cavigal"')
        self.assertContains(response, 'aria-valuetext="8 sur 11"')

    def test_navigation_marks_the_teams_page(self):
        response = self.client.get(self.url)

        self.assertContains(response, f'href="{self.url}" aria-current="page"')

    def test_valid_form_creates_the_team_and_redirects_with_a_message(self):
        response = self.client.post(self.url, {"nom": "AS Nice Est", "ville": "Nice"}, follow=True)

        self.assertRedirects(response, self.url)
        self.assertTrue(Equipe.objects.filter(nom="AS Nice Est").exists())
        self.assertContains(response, "Équipe « AS Nice Est » créée.")

    def test_invalid_form_is_shown_again_with_its_errors(self):
        response = self.client.post(self.url, {"nom": "", "ville": "Nice"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'aria-invalid="true"')
        self.assertContains(response, 'value="Nice"')
        self.assertFalse(Equipe.objects.exists())

    def test_duplicate_name_is_refused_on_the_name_field(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")

        response = self.client.post(self.url, {"nom": "cavigal", "ville": "Nice"})

        self.assertEqual(response.context["form"].errors, {"nom": [NOM_EQUIPE_DEJA_PRIS]})
        self.assertEqual(Equipe.objects.count(), 1)

    def test_search_by_name_ignores_case(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")
        Equipe.objects.create(nom="FC Antibes", ville="Antibes")

        response = self.client.get(self.url, {"q": "  ANTI "})

        self.assertEqual([e.nom for e in response.context["page_obj"]], ["FC Antibes"])
        self.assertEqual(response.context["query"], "ANTI")
        self.assertContains(response, "1 équipe trouvée")
        self.assertContains(response, "Effacer la recherche")

    def test_search_without_result(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")

        response = self.client.get(self.url, {"q": "Monaco"})

        self.assertContains(response, "Aucune équipe ne correspond à cette recherche.")
        self.assertContains(response, "0 équipe trouvée")

    def test_empty_list_invites_to_create_the_first_team(self):
        response = self.client.get(self.url)

        self.assertContains(response, "Aucune équipe pour l'instant.")
        self.assertNotContains(response, "<table")

    def test_pagination_by_20_keeps_the_search(self):
        Equipe.objects.bulk_create(Equipe(nom=f"Équipe {n:02}", ville="Nice") for n in range(25))

        first = self.client.get(self.url, {"q": "équipe"})
        second = self.client.get(self.url, {"q": "équipe", "page": 2})

        self.assertEqual(len(first.context["page_obj"]), 20)
        self.assertContains(first, "25 équipes trouvées")
        self.assertContains(first, 'href="?q=%C3%A9quipe&amp;page=2"')
        self.assertEqual(len(second.context["page_obj"]), 5)

    def test_unknown_page_shows_the_last_page(self):
        Equipe.objects.bulk_create(Equipe(nom=f"Équipe {n:02}", ville="Nice") for n in range(25))

        response = self.client.get(self.url, {"page": 99})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["page_obj"].number, 2)
