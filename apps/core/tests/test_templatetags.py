from django import forms
from django.core.paginator import Paginator
from django.template import Context, Template
from django.test import RequestFactory, SimpleTestCase

from apps.core.forms import CatalogueForm
from apps.core.templatetags.ui import field_widget, initials, page_range


class FieldWidgetTests(SimpleTestCase):
    def test_text_field_gets_the_bootstrap_class_and_its_help(self):
        html = field_widget(CatalogueForm()["nom"])

        self.assertIn('class="form-control"', html)
        self.assertIn('aria-describedby="id_nom-aide"', html)
        self.assertNotIn("aria-invalid", html)

    def test_choice_field_is_a_select_shown_as_a_list(self):
        html = field_widget(CatalogueForm()["poste"])

        self.assertIn('class="form-select"', html)
        self.assertIn("data-select-menu", html)

    def test_text_and_multiple_choice_fields_are_not_lists(self):
        class Form(forms.Form):
            postes = forms.MultipleChoiceField(choices=[("a", "A")])

        self.assertNotIn("data-select-menu", field_widget(CatalogueForm()["nom"]))
        self.assertNotIn("data-select-menu", field_widget(Form()["postes"]))

    def test_field_without_help_or_error_has_no_description(self):
        self.assertNotIn("aria-describedby", field_widget(CatalogueForm()["ville"]))

    def test_invalid_field_is_flagged_and_linked_to_its_error(self):
        form = CatalogueForm({"nom": "", "poste": "M"})
        form.is_valid()

        html = field_widget(form["nom"])

        self.assertIn('class="form-control is-invalid"', html)
        self.assertIn('aria-invalid="true"', html)
        self.assertIn('aria-describedby="id_nom-aide id_nom-erreur"', html)


class QueryReplaceTests(SimpleTestCase):
    def test_replaces_one_parameter_and_keeps_the_others(self):
        request = RequestFactory().get("/equipes/", {"q": "Nice", "page": "1"})
        template = Template("{% load ui %}{% query_replace page=3 %}")

        self.assertEqual(template.render(Context({"request": request})), "?q=Nice&amp;page=3")


class QueryRemoveTests(SimpleTestCase):
    def render(self, **params):
        request = RequestFactory().get("/joueurs/", params)
        return Template('{% load ui %}{% query_remove "q" "page" %}').render(Context({"request": request}))

    def test_keeps_the_other_parameters(self):
        self.assertEqual(self.render(q="hugo", poste="gardien", page="2"), "?poste=gardien")

    def test_falls_back_to_the_page_address(self):
        self.assertEqual(self.render(q="hugo"), "/joueurs/")


class HiddenQueryInputsTests(SimpleTestCase):
    def test_repeats_the_active_filters_escaped(self):
        request = RequestFactory().get("/joueurs/", {"q": "hugo", "poste": 'a"b', "page": "2"})
        html = Template('{% load ui %}{% hidden_query_inputs "q" "page" %}').render(Context({"request": request}))

        self.assertEqual(html, '<input type="hidden" name="poste" value="a&quot;b">')


class PageRangeTests(SimpleTestCase):
    def test_elides_distant_pages(self):
        page = Paginator(range(200), 20).get_page(5)

        self.assertEqual(page_range(page), [1, "…", 4, 5, 6, "…", 10])


class InitialsTests(SimpleTestCase):
    def test_first_letters_of_the_first_two_words(self):
        self.assertEqual(initials("AS Nice Est"), "AN")

    def test_first_two_letters_of_a_single_word(self):
        self.assertEqual(initials("Cavigal"), "CA")

    def test_empty_name(self):
        self.assertEqual(initials(""), "")
