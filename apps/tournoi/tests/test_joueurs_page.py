from unittest import mock

from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import resolve, reverse

from apps.tournoi.forms import EquipeChoiceField, JoueurForm
from apps.tournoi.models import Equipe, Joueur, Poste
from apps.tournoi.views import JoueurListCreateView


def remplir(equipe, nombre=Equipe.MAX_JOUEURS):
    Joueur.objects.bulk_create(Joueur(nom=f"J{i}", poste=Poste.MILIEU, equipe=equipe) for i in range(nombre))


class JoueurFormTests(TestCase):
    def test_team_labels_show_the_squad_size(self):
        cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        complete = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        remplir(cavigal, 8)
        remplir(complete)

        html = str(JoueurForm()["equipe"])

        self.assertIn(">Cavigal (8/11)</option>", html)
        self.assertIn("disabled>FC Antibes (11/11), complète</option>", html)
        self.assertIn('<option value="" selected>Sans équipe</option>', html)

    def test_team_options_carry_name_and_squad_size_for_the_list(self):
        cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        complete = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        remplir(cavigal, 8)
        remplir(complete)

        html = str(JoueurForm()["equipe"])

        self.assertIn(f'value="{cavigal.pk}" data-libelle="Cavigal" data-meta="8/11"', html)
        self.assertIn(f'value="{complete.pk}" data-libelle="FC Antibes" data-meta="complète" disabled', html)
        self.assertNotIn('data-libelle="Sans', html)

    def test_current_team_stays_selectable_when_full(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        remplir(equipe)

        html = str(JoueurForm(instance=equipe.joueurs.first())["equipe"])

        self.assertNotIn("disabled", html)

    def test_standalone_field_annotates_the_squad_size(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")

        self.assertEqual(EquipeChoiceField().label_from_instance(EquipeChoiceField().queryset.get()), "Cavigal (0/11)")

    def test_position_has_a_prompt_and_the_four_positions(self):
        choices = JoueurForm().fields["poste"].choices

        self.assertEqual(choices, [("", "Choisir un poste"), *Poste.choices])

    def test_full_team_is_refused_by_the_model(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        remplir(equipe)

        form = JoueurForm({"nom": "Hugo", "poste": Poste.GARDIEN, "equipe": equipe.pk})

        self.assertFalse(form.is_valid())
        self.assertIn("compte déjà 11 joueurs", form.errors["equipe"][0])


class JoueursPageTests(TestCase):
    url = "/joueurs/"

    def test_route(self):
        self.assertEqual(reverse("tournoi:joueurs"), self.url)
        self.assertIs(resolve(self.url).func.view_class, JoueurListCreateView)

    def test_lists_players_with_position_and_team(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=equipe)
        Joueur.objects.create(nom="Libre", poste=Poste.MILIEU)

        response = self.client.get(self.url)

        self.assertTemplateUsed(response, "tournoi/joueurs.html")
        self.assertContains(response, '<span class="chip">Gardien</span>', html=True)
        self.assertContains(response, "<span>Cavigal</span>", html=True)
        self.assertContains(response, '<span class="text-body-secondary">Sans équipe</span>', html=True)
        self.assertContains(response, "2 joueurs")
        self.assertContains(response, f'href="{self.url}" aria-current="page"')

    def test_each_row_has_a_team_menu(self):
        cavigal = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")
        monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        remplir(antibes)
        Joueur.objects.create(nom="Zinedine", poste=Poste.MILIEU, equipe=cavigal)

        html = self.client.get(self.url, {"q": "zinedine"}).content.decode()

        self.assertIn('Changer<span class="visually-hidden"> l\'équipe de Zinedine</span>', html)
        self.assertIn('class="dropdown-item dropdown-item--current disabled" aria-current="true"', html)
        self.assertIn(f'name="equipe" value="{antibes.pk}" class="dropdown-item" disabled>FC Antibes', html)
        self.assertIn(f'name="equipe" value="{monaco.pk}" class="dropdown-item">AS Monaco', html)
        self.assertIn("Retirer de l'équipe", html)

    def test_a_player_without_team_has_nothing_to_leave(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")
        Joueur.objects.create(nom="Libre", poste=Poste.MILIEU)

        html = self.client.get(self.url).content.decode()

        self.assertIn('Affecter<span class="visually-hidden"> l\'équipe de Libre</span>', html)
        self.assertNotIn("Retirer de l", html)
        self.assertNotIn("dropdown-item--current", html)

    def test_menu_without_any_team(self):
        Joueur.objects.create(nom="Libre", poste=Poste.MILIEU)

        self.assertContains(self.client.get(self.url), "Aucune équipe pour l'instant.")

    def test_list_query_count_does_not_grow_with_players(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        remplir(equipe, 10)

        # Session-free GET: page count, page rows (with their team), creation dropdown, row dropdowns.
        with self.assertNumQueries(4):
            self.client.get(self.url)

    def test_filter_by_position(self):
        Joueur.objects.create(nom="Hugo", poste=Poste.GARDIEN)
        Joueur.objects.create(nom="Zidane", poste=Poste.MILIEU)

        response = self.client.get(self.url, {"poste": "gardien"})

        self.assertEqual([j.nom for j in response.context["page_obj"]], ["Hugo"])
        self.assertContains(response, 'href="?poste=gardien" aria-current="true">Gardien</a>')
        self.assertContains(response, "1 joueur trouvé")

    def test_row_forms_carry_the_list_filters(self):
        Joueur.objects.create(nom="Hugo", poste=Poste.GARDIEN)

        response = self.client.get(self.url, {"poste": "gardien", "q": "hu"})

        self.assertContains(response, '<input type="hidden" name="retour" value="poste=gardien&amp;q=hu">')

    def test_unknown_position_is_ignored(self):
        Joueur.objects.create(nom="Hugo", poste=Poste.GARDIEN)

        response = self.client.get(self.url, {"poste": "libero"})

        self.assertEqual(len(response.context["page_obj"]), 1)
        self.assertFalse(response.context["filtre_actif"])

    def test_search_and_position_combine(self):
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN)
        Joueur.objects.create(nom="Hugo Ekitike", poste=Poste.ATTAQUANT)

        response = self.client.get(self.url, {"q": "hugo", "poste": "attaquant"})

        self.assertEqual([j.nom for j in response.context["page_obj"]], ["Hugo Ekitike"])

    def test_empty_states(self):
        self.assertContains(self.client.get(self.url), "Aucun joueur pour l'instant.")
        self.assertContains(self.client.get(self.url, {"q": "x"}), "Aucun joueur ne correspond à cette recherche.")

    def test_valid_form_creates_the_player(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")

        data = {"nom": "Hugo", "poste": "gardien", "equipe": equipe.pk}
        response = self.client.post(self.url, data, follow=True)

        self.assertRedirects(response, self.url)
        self.assertEqual(Joueur.objects.get().equipe, equipe)
        self.assertContains(response, "Joueur « Hugo » créé.")

    def test_player_without_team(self):
        self.client.post(self.url, {"nom": "Hugo", "poste": "gardien", "equipe": ""})

        self.assertIsNone(Joueur.objects.get().equipe)

    def test_team_filled_meanwhile_is_reported_on_the_form(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        erreur = ValidationError({"equipe": "Cavigal compte déjà 11 joueurs, le maximum pour une équipe."})

        with mock.patch.object(Joueur, "save", side_effect=erreur):
            response = self.client.post(self.url, {"nom": "Hugo", "poste": "gardien", "equipe": equipe.pk})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "compte déjà 11 joueurs")
        self.assertFalse(Joueur.objects.exists())


class AffectationTests(TestCase):
    def setUp(self):
        self.equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        self.joueur = Joueur.objects.create(nom="Hugo", poste=Poste.GARDIEN)
        self.url = reverse("tournoi:joueur-equipe", args=[self.joueur.pk])

    def test_route(self):
        self.assertEqual(self.url, f"/joueurs/{self.joueur.pk}/equipe/")

    def test_assigns_and_returns_to_the_same_list_page(self):
        response = self.client.post(self.url, {"equipe": self.equipe.pk, "retour": "poste=gardien&page=2"})

        self.assertRedirects(response, "/joueurs/?poste=gardien&page=2", fetch_redirect_response=False)
        self.joueur.refresh_from_db()
        self.assertEqual(self.joueur.equipe, self.equipe)
        self.assertContains(self.client.get("/joueurs/"), "Hugo affecté à Cavigal.")

    def test_removes_the_player_from_their_team(self):
        self.joueur.equipe = self.equipe
        self.joueur.save()

        response = self.client.post(self.url, {"equipe": ""}, follow=True)

        self.joueur.refresh_from_db()
        self.assertIsNone(self.joueur.equipe)
        self.assertContains(response, "Hugo n&#x27;a plus d&#x27;équipe.")

    def test_full_team_is_refused_with_a_message(self):
        remplir(self.equipe)

        response = self.client.post(self.url, {"equipe": self.equipe.pk}, follow=True)

        self.joueur.refresh_from_db()
        self.assertIsNone(self.joueur.equipe)
        self.assertContains(response, "Cavigal compte déjà 11 joueurs")
        self.assertContains(response, "toaster__item--danger")

    def test_team_filled_meanwhile_is_refused_with_a_message(self):
        erreur = ValidationError({"equipe": "Cavigal compte déjà 11 joueurs, le maximum pour une équipe."})

        with mock.patch.object(Joueur, "save", side_effect=erreur):
            response = self.client.post(self.url, {"equipe": self.equipe.pk}, follow=True)

        self.assertContains(response, "compte déjà 11 joueurs")

    def test_unknown_team_is_refused(self):
        response = self.client.post(self.url, {"equipe": 999999}, follow=True)

        self.assertContains(response, "toaster__item--danger")

    def test_return_address_is_always_built_on_this_site(self):
        retour = "next=https://exemple.org/&q=hugo&autre=x"
        response = self.client.post(self.url, {"equipe": "", "retour": retour})

        self.assertRedirects(response, "/joueurs/?q=hugo", fetch_redirect_response=False)

    def test_without_return_filters_goes_back_to_the_list(self):
        response = self.client.post(self.url, {"equipe": ""})

        self.assertRedirects(response, "/joueurs/", fetch_redirect_response=False)

    def test_unknown_player_is_not_found(self):
        response = self.client.post(reverse("tournoi:joueur-equipe", args=[999999]), {"equipe": ""})

        self.assertEqual(response.status_code, 404)

    def test_only_post_is_allowed(self):
        self.assertEqual(self.client.get(self.url).status_code, 405)
