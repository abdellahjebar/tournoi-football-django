from django.contrib.messages import constants
from django.contrib.messages.storage.base import Message
from django.template.loader import render_to_string
from django.test import RequestFactory, SimpleTestCase, TestCase, override_settings
from django.urls import reverse
from django.views.defaults import server_error


class BaseLayoutTests(TestCase):
    def test_pages_share_the_base_layout(self):
        response = self.client.get(reverse("core:home"))

        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "dist/css/app.css")
        self.assertContains(response, 'href="#contenu"')
        self.assertContains(response, 'id="contenu"')

    def test_color_scheme_follows_the_system(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, '<meta name="color-scheme" content="light dark">')
        self.assertNotContains(response, "data-bs-theme")

    def test_current_page_is_marked_in_the_navigation(self):
        response = self.client.get(reverse("core:home"))

        self.assertContains(response, 'aria-current="page"', count=1)

    def test_error_message_uses_the_danger_alert(self):
        html = render_to_string("base.html", {"messages": [Message(constants.ERROR, "Équipe complète.")]})

        self.assertIn("alert-danger", html)
        self.assertIn("Équipe complète.", html)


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
