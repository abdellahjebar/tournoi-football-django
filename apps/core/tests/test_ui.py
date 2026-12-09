from django.contrib.messages import constants
from django.contrib.messages.storage.base import Message
from django.core.paginator import Paginator
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.views.defaults import server_error

from apps.core.forms import CatalogueForm


class BaseLayoutTests(TestCase):
    def test_pages_share_the_base_layout(self):
        response = self.client.get(reverse("tournoi:accueil"))

        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "dist/css/app.css")
        self.assertContains(response, 'href="#contenu"')
        self.assertContains(response, 'id="contenu"')

    def test_light_mode_only(self):
        response = self.client.get(reverse("tournoi:accueil"))

        self.assertContains(response, '<meta name="color-scheme" content="light">')
        self.assertNotContains(response, "data-bs-theme")

    def test_current_page_is_marked_in_the_navigation(self):
        response = self.client.get(reverse("tournoi:accueil"))

        self.assertContains(response, 'aria-current="page"', count=1)

    def test_sticky_header_without_title(self):
        response = self.client.get(reverse("tournoi:equipes"))

        self.assertContains(response, '<header class="app-header" data-app-header>')
        self.assertContains(response, "data-header-sentinel")
        self.assertContains(response, "dist/js/header.js")
        self.assertNotContains(response, "navbar-brand")
        self.assertNotContains(response, "navbar-toggler")
        self.assertContains(response, 'class="app-nav__link active" href="/equipes/" aria-current="page"')

    def test_footer_links_point_to_real_pages(self):
        response = self.client.get(reverse("tournoi:accueil"))

        self.assertContains(response, '<nav class="app-footer__nav" aria-label="Pied de page">')
        for name in ("tournoi:equipes", "tournoi:joueurs", "api-docs", "api-schema", "api:api-root"):
            self.assertContains(response, f'href="{reverse(name)}"')
        self.assertContains(
            response, 'href="https://github.com/abdellahjebar/tournoi-football-django/blob/main/LICENSE"'
        )
        self.assertNotContains(response, 'href="#"')

    def test_messages_become_notifications(self):
        messages = [Message(constants.SUCCESS, "Équipe créée."), Message(constants.ERROR, "Équipe complète.")]
        html = render_to_string("base.html", {"messages": messages})

        self.assertIn(
            '<section class="toaster-region" aria-label="Notifications (Alt+T)" tabindex="-1" data-toaster>', html
        )
        self.assertIn('class="toaster__item toaster__item--success" role="status" data-duree="4000"', html)
        self.assertIn('class="toaster__item toaster__item--danger" role="alert" data-duree="0"', html)
        self.assertIn("Équipe complète.", html)
        self.assertNotIn("alert-dismissible", html)

    def test_htmx_is_loaded_and_locked_down(self):
        html = render_to_string("base.html", {})

        self.assertIn("dist/js/htmx.min.js", html)
        self.assertIn("dist/js/htmx-app.js", html)
        self.assertIn('"allowEval":false', html)
        self.assertIn('"selfRequestsOnly":true', html)
        self.assertIn('tabindex="-1" hx-history-elt>', html)
        self.assertIn('<p class="visually-hidden" aria-live="polite" data-annonce-region></p>', html)

    def test_list_script_and_icon_sprite_address(self):
        html = render_to_string("base.html", {})

        self.assertIn("dist/js/select-menu.js", html)
        self.assertIn('data-icones="/static/dist/icons.svg"', html)

    def test_notification_script_and_templates_are_always_there(self):
        html = render_to_string("base.html", {})

        self.assertIn("dist/js/toaster.js", html)
        for niveau in ("success", "info", "warning", "danger"):
            self.assertIn(f'<template data-modele="{niveau}">', html)


class PageHeaderComponentTests(SimpleTestCase):
    template = "components/page_header.html"

    def test_title_only(self):
        html = render_to_string(self.template, {"title": "Équipes"})

        self.assertInHTML('<h1 class="page-header__title">Équipes</h1>', html)
        self.assertNotIn("page-header__lead", html)
        self.assertNotIn("btn", html)

    def test_lead_and_action(self):
        context = {"title": "Équipes", "lead": "Les équipes inscrites.", "action_url": "/x/", "action_label": "Ajouter"}
        html = render_to_string(self.template, context)

        self.assertInHTML('<p class="page-header__lead">Les équipes inscrites.</p>', html)
        self.assertInHTML('<a class="btn btn-primary" href="/x/">Ajouter</a>', html)

    def test_action_with_icon(self):
        context = {"title": "Équipes", "action_url": "/x/", "action_label": "Ajouter", "action_icon": "plus"}
        html = render_to_string(self.template, context)

        self.assertIn("#i-plus", html)


class IconComponentTests(SimpleTestCase):
    def test_icon_points_to_the_sprite_and_is_hidden_from_screen_readers(self):
        html = render_to_string("components/icon.html", {"name": "plus"})

        self.assertIn('href="/static/dist/icons.svg#i-plus"', html)
        self.assertIn('aria-hidden="true"', html)
        self.assertIn('class="icon"', html)

    def test_extra_classes(self):
        html = render_to_string("components/icon.html", {"name": "plus", "class": "mt-1"})

        self.assertIn('class="icon mt-1"', html)


class FormFieldComponentTests(SimpleTestCase):
    template = "components/form_field.html"

    def test_label_help_and_field(self):
        html = render_to_string(self.template, {"field": CatalogueForm()["nom"]})

        self.assertInHTML('<label class="form-label fw-medium" for="id_nom">Nom de l\'équipe</label>', html)
        self.assertIn('<div id="id_nom-aide" class="form-text">50 caractères au maximum.</div>', html)
        self.assertNotIn("invalid-feedback", html)

    def test_optional_field_is_marked(self):
        html = render_to_string(self.template, {"field": CatalogueForm()["ville"]})

        self.assertIn("(facultatif)", html)

    def test_error_is_shown_under_the_field(self):
        form = CatalogueForm({"nom": "", "poste": "M"})
        form.is_valid()

        html = render_to_string(self.template, {"field": form["nom"]})

        self.assertIn('<div id="id_nom-erreur" class="invalid-feedback">Ce champ est obligatoire.</div>', html)


class SearchFieldComponentTests(SimpleTestCase):
    template = "components/search_field.html"

    def render(self, **context):
        return render_to_string(self.template, {"request": RequestFactory().get("/equipes/"), **context})

    def test_empty_search(self):
        html = self.render(label="Rechercher une équipe")

        self.assertIn('role="search"', html)
        self.assertIn('<label class="visually-hidden" for="recherche-q">Rechercher une équipe</label>', html)
        self.assertNotIn("Effacer la recherche", html)

    def test_search_keeps_the_active_filters(self):
        request = RequestFactory().get("/joueurs/", {"poste": "gardien", "q": "hugo", "page": "2"})
        html = render_to_string(self.template, {"request": request, "label": "x", "value": "hugo"})

        self.assertIn('<input type="hidden" name="poste" value="gardien">', html)
        self.assertNotIn('name="page"', html)
        self.assertIn('href="?poste=gardien" aria-label="Effacer la recherche"', html)

    def test_active_search_can_be_cleared(self):
        html = self.render(label="Rechercher une équipe", value="Nice")

        self.assertIn('value="Nice"', html)
        self.assertIn('href="/equipes/" aria-label="Effacer la recherche"', html)


class PaginationComponentTests(SimpleTestCase):
    template = "components/pagination.html"

    def render(self, number, count=200):
        page = Paginator(range(count), 20).get_page(number)
        return render_to_string(self.template, {"page": page, "request": RequestFactory().get("/equipes/", {"q": "a"})})

    def test_nothing_for_a_single_page(self):
        self.assertEqual(self.render(1, count=5).strip(), "")

    def test_first_page_has_no_previous_link(self):
        html = self.render(1)

        self.assertNotIn("Page précédente", html)
        self.assertIn('href="?q=a&amp;page=2" aria-label="Page suivante"', html)
        self.assertIn('<span class="page-link" aria-current="page">1</span>', html)

    def test_middle_page_keeps_the_search_and_elides_far_pages(self):
        html = self.render(5)

        self.assertIn('href="?q=a&amp;page=4" aria-label="Page précédente"', html)
        self.assertIn("…", html)

    def test_last_page_has_no_next_link(self):
        self.assertNotIn("Page suivante", self.render(10))


class EmptyStateComponentTests(SimpleTestCase):
    template = "components/empty_state.html"

    def test_without_action(self):
        html = render_to_string(self.template, {"icon": "users", "title": "Aucune équipe"})

        self.assertIn('<p class="empty-state__title">Aucune équipe</p>', html)
        self.assertNotIn("btn", html)

    def test_with_text_and_action(self):
        context = {
            "icon": "search-x",
            "title": "Aucun résultat",
            "text": "Essayez un autre nom.",
            "action_url": "/x/",
            "action_label": "Effacer",
        }
        html = render_to_string(self.template, context)

        self.assertIn('<p class="empty-state__text">Essayez un autre nom.</p>', html)
        self.assertInHTML('<a class="btn btn-secondary" href="/x/">Effacer</a>', html)


class ToastComponentTests(SimpleTestCase):
    template = "components/toast.html"

    def render(self, level):
        return render_to_string(self.template, {"level": level, "texte": "Texte"})

    def test_success_and_info_close_by_themselves_and_are_announced_politely(self):
        for level, icon in (("success", "circle-check"), ("info", "info"), ("debug", "info")):
            with self.subTest(level=level):
                html = self.render(level)
                self.assertIn('role="status" data-duree="4000"', html)
                self.assertIn(f"#i-{icon}", html)

    def test_warnings_and_errors_stay_and_are_announced_at_once(self):
        for level, icon in (("warning", "triangle-alert"), ("danger", "circle-alert")):
            with self.subTest(level=level):
                html = self.render(level)
                self.assertIn('role="alert" data-duree="0"', html)
                self.assertIn(f"#i-{icon}", html)

    def test_message_and_close_button(self):
        html = self.render("success")

        self.assertIn('<p class="toaster__message">Texte</p>', html)
        self.assertIn('aria-label="Fermer la notification" data-toaster-fermer', html)


class MeterComponentTests(SimpleTestCase):
    template = "components/meter.html"

    def test_accessible_value(self):
        html = render_to_string(self.template, {"value": 8, "max": 11, "label": "Effectif de Cavigal"})

        self.assertIn('role="meter" aria-label="Effectif de Cavigal"', html)
        self.assertIn('aria-valuenow="8" aria-valuemin="0" aria-valuemax="11" aria-valuetext="8 sur 11"', html)
        self.assertIn('style="width: 73%"', html)
        self.assertNotIn("meter--full", html)

    def test_full(self):
        html = render_to_string(self.template, {"value": 11, "max": 11, "label": "x"})

        self.assertIn("meter--full", html)


class ChipComponentTests(SimpleTestCase):
    def test_neutral_and_accent(self):
        self.assertInHTML(
            '<span class="chip">Gardien</span>', render_to_string("components/chip.html", {"label": "Gardien"})
        )
        self.assertIn(
            "chip chip--accent", render_to_string("components/chip.html", {"label": "x", "variant": "accent"})
        )


class SegmentedControlComponentTests(SimpleTestCase):
    def test_links_with_the_current_option(self):
        items = [
            {"label": "Tous", "url": "/joueurs/", "active": False},
            {"label": "Gardien", "url": "?poste=gardien", "active": True},
        ]
        html = render_to_string("components/segmented_control.html", {"items": items, "label": "Filtrer par poste"})

        self.assertIn('<nav class="segmented-control" aria-label="Filtrer par poste">', html)
        self.assertIn('href="?poste=gardien" aria-current="true">Gardien</a>', html)
        self.assertEqual(html.count("aria-current"), 1)


class CatalogueTests(TestCase):
    @override_settings(UI_CATALOGUE=False)
    def test_hidden_when_disabled(self):
        response = self.client.get(reverse("core:catalogue"))

        self.assertEqual(response.status_code, 404)

    @override_settings(UI_CATALOGUE=True)
    def test_lists_components_when_enabled(self):
        response = self.client.get(reverse("core:catalogue"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "components/page_header.html")
        self.assertIn("plus", response.context["icon_names"])
        self.assertContains(response, "components/form_field.html")
        self.assertContains(response, "components/pagination.html")
        self.assertContains(response, "components/segmented_control.html")
        self.assertContains(response, "dropdown-item--current")
        self.assertContains(response, 'data-toaster-afficher="danger"')
        self.assertContains(response, "components/site_footer.html")
        self.assertContains(response, "components/stat.html")
        self.assertContains(response, '<span class="resultat__equipe text-end fw-semibold">OGC Nice</span>')


class ErrorPageTests(TestCase):
    def test_not_found_page(self):
        response = self.client.get("/adresse-inexistante/")

        self.assertEqual(response.status_code, 404)
        self.assertTemplateUsed(response, "404.html")
        self.assertContains(response, "Page introuvable", status_code=404)

    def test_server_error_page(self):
        response = server_error(RequestFactory().get("/"))

        self.assertEqual(response.status_code, 500)
        self.assertIn("Erreur du serveur", response.content.decode())


class ConfirmDialogTests(SimpleTestCase):
    def rendre(self, **contexte):
        return render_to_string(
            "components/confirm_dialog.html", {"id": "d", "title": "Supprimer ?", "text": "Définitif.", **contexte}
        )

    def test_avec_action_un_formulaire_post_et_annuler(self):
        html = self.rendre(action_url="/equipes/1/supprimer/", action_label="Supprimer")

        self.assertIn('aria-labelledby="d-titre"', html)
        self.assertIn('aria-describedby="d-texte"', html)
        self.assertIn(
            '<form class="modal-footer" method="post" action="/equipes/1/supprimer/" data-confirm-form>', html
        )
        self.assertIn('data-bs-dismiss="modal">Annuler</button>', html)
        self.assertIn('class="btn btn-danger" data-confirm-bouton>Supprimer</button>', html)
        self.assertNotIn("data-confirm-retour", html)
        self.assertNotIn("data-confirm-fermer", html)

    def test_sans_action_explique_seulement(self):
        html = self.rendre()

        self.assertNotIn("<form", html)
        self.assertIn('data-bs-dismiss="modal">Fermer</button>', html)

    def test_partage_les_deux_pieds_le_script_choisit(self):
        html = render_to_string("components/confirm_dialog.html", {"id": "confirmation", "partage": True})

        self.assertIn('<form class="modal-footer" method="post" action="" data-confirm-form>', html)
        self.assertIn('<input type="hidden" name="retour" value="" data-confirm-retour>', html)
        self.assertIn('<div class="modal-footer" hidden data-confirm-fermer>', html)
