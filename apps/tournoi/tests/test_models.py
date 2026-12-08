from unittest import mock

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import IntegrityError
from django.test import TestCase

from apps.tournoi.models import NOM_EQUIPE_DEJA_PRIS, Equipe


class EquipeModelTests(TestCase):
    def test_str_is_the_name(self):
        self.assertEqual(str(Equipe(nom="OGC Nice", ville="Nice")), "OGC Nice")

    def test_name_is_limited_to_50_characters(self):
        equipe = Equipe(nom="x" * 51, ville="Nice")

        with self.assertRaises(ValidationError) as ctx:
            equipe.full_clean()

        self.assertIn("nom", ctx.exception.message_dict)

    def test_name_and_city_are_required(self):
        with self.assertRaises(ValidationError) as ctx:
            Equipe(nom="", ville="").full_clean()

        self.assertEqual(set(ctx.exception.message_dict), {"nom", "ville"})

    def test_name_is_unique_whatever_the_case(self):
        Equipe.objects.create(nom="AS Nice Est", ville="Nice")

        with self.assertRaises(ValidationError) as ctx:
            Equipe(nom="as nice est", ville="Nice").full_clean()

        self.assertEqual(ctx.exception.message_dict, {"nom": [NOM_EQUIPE_DEJA_PRIS]})

    def test_the_database_also_rejects_a_duplicate_name(self):
        Equipe.objects.create(nom="AS Nice Est", ville="Nice")

        with self.assertRaises(IntegrityError):
            Equipe.objects.create(nom="AS NICE EST", ville="Nice")

    def test_a_team_keeps_its_own_name_when_updated(self):
        equipe = Equipe.objects.create(nom="AS Nice Est", ville="Nice")
        equipe.ville = "Saint-Laurent-du-Var"

        equipe.full_clean()

    def test_other_constraint_errors_stay_general(self):
        error = ValidationError({NON_FIELD_ERRORS: ["Autre règle."]})
        equipe = Equipe(nom="OGC Nice", ville="Nice")

        with (
            mock.patch("django.db.models.Model.validate_constraints", side_effect=error),
            self.assertRaises(ValidationError) as ctx,
        ):
            equipe.validate_constraints()

        self.assertEqual(ctx.exception.message_dict, {NON_FIELD_ERRORS: ["Autre règle."]})

    def test_teams_are_sorted_by_name_whatever_the_case(self):
        for nom in ["olympique Sophia", "AS Nice Est", "Cavigal"]:
            Equipe.objects.create(nom=nom, ville="Nice")

        self.assertEqual(
            list(Equipe.objects.values_list("nom", flat=True)),
            ["AS Nice Est", "Cavigal", "olympique Sophia"],
        )
