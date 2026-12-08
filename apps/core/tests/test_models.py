from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.test import SimpleTestCase

from apps.core.models import ConstraintErrorFieldsMixin


class ModeleQuiEchoue:
    def validate_constraints(self, exclude=None):
        raise ValidationError({"ville": ["Ville refusée."], NON_FIELD_ERRORS: ["Nom déjà pris.", "Autre règle."]})


class Modele(ConstraintErrorFieldsMixin, ModeleQuiEchoue):
    constraint_error_fields = {"Nom déjà pris.": "nom"}  # noqa: RUF012


class ConstraintErrorFieldsMixinTests(SimpleTestCase):
    def test_known_messages_move_to_their_field_and_the_others_stay(self):
        with self.assertRaises(ValidationError) as ctx:
            Modele().validate_constraints()

        self.assertEqual(
            ctx.exception.message_dict,
            {"ville": ["Ville refusée."], "nom": ["Nom déjà pris."], NON_FIELD_ERRORS: ["Autre règle."]},
        )
