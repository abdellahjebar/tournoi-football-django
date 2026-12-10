from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError
from django.test import SimpleTestCase
from rest_framework import exceptions

from apps.core.exceptions import api_exception_handler
from apps.tournoi.models import But, Match


class ApiExceptionHandlerTests(SimpleTestCase):
    def handle(self, exc):
        return api_exception_handler(exc, context={})

    def test_validation_error_keeps_field_details(self):
        response = self.handle(exceptions.ValidationError({"nom": ["Ce champ est obligatoire."]}))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.data,
            {
                "error": {
                    "status": 400,
                    "code": "invalid",
                    "message": "Les données envoyées ne sont pas valides.",
                    "details": {"nom": ["Ce champ est obligatoire."]},
                }
            },
        )

    def test_django_validation_error_from_a_model_becomes_a_400(self):
        response = self.handle(DjangoValidationError({"equipe": ["Une équipe compte au plus 11 joueurs."]}))

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"]["details"], {"equipe": ["Une équipe compte au plus 11 joueurs."]})

    def test_django_validation_error_without_field_goes_to_non_field_errors(self):
        response = self.handle(DjangoValidationError("Rencontre déjà jouée."))

        self.assertEqual(response.data["error"]["details"], {"non_field_errors": ["Rencontre déjà jouée."]})

    def test_not_found_has_the_same_shape(self):
        response = self.handle(exceptions.NotFound())

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.data["error"]["code"], "not_found")
        self.assertIsNone(response.data["error"]["details"])

    def test_unhandled_exception_is_left_to_django(self):
        self.assertIsNone(self.handle(RuntimeError("boom")))


class ProtectedErrorTests(SimpleTestCase):
    def handle(self, objets):
        return api_exception_handler(ProtectedError("protected", objets), context={})

    def test_becomes_a_409_saying_what_blocks_the_deletion(self):
        response = self.handle({Match(pk=1), Match(pk=2), Match(pk=3)})

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.data,
            {
                "error": {
                    "status": 409,
                    "code": "protected",
                    "message": "Suppression impossible : 3 matchs en dépendent.",
                    "details": None,
                }
            },
        )

    def test_singular(self):
        self.assertEqual(
            self.handle({Match(pk=1)}).data["error"]["message"], "Suppression impossible : 1 match en dépend."
        )

    def test_names_each_kind_of_object(self):
        objets = {Match(pk=n) for n in range(1, 6)} | {But(pk=1), But(pk=2)}

        self.assertEqual(
            self.handle(objets).data["error"]["message"], "Suppression impossible : 5 matchs et 2 buts en dépendent."
        )

    def test_one_object_of_each_kind(self):
        self.assertEqual(
            self.handle({Match(pk=1), But(pk=1)}).data["error"]["message"],
            "Suppression impossible : 1 but et 1 match en dépendent.",
        )

    def test_generic_message_without_objects(self):
        message = self.handle(set()).data["error"]["message"]

        self.assertEqual(message, "Suppression impossible : d'autres données en dépendent.")
