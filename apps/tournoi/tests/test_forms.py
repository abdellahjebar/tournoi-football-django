from django.test import TestCase

from apps.tournoi.forms import EquipeForm
from apps.tournoi.models import NOM_EQUIPE_DEJA_PRIS, Equipe


class EquipeFormTests(TestCase):
    def test_valid_data(self):
        form = EquipeForm({"nom": "Cavigal", "ville": "Nice"})

        self.assertTrue(form.is_valid(), form.errors)

    def test_name_longer_than_50_characters(self):
        form = EquipeForm({"nom": "x" * 51, "ville": "Nice"})

        self.assertFalse(form.is_valid())
        self.assertIn("nom", form.errors)

    def test_duplicate_name_is_reported_on_the_name_field(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")

        form = EquipeForm({"nom": "CAVIGAL", "ville": "Nice"})

        self.assertFalse(form.is_valid())
        self.assertEqual(form.errors, {"nom": [NOM_EQUIPE_DEJA_PRIS]})

    def test_browser_hints(self):
        html = str(EquipeForm()["nom"])

        self.assertIn('maxlength="50"', html)
        self.assertIn("required", html)
        self.assertIn('autocomplete="organization"', html)
