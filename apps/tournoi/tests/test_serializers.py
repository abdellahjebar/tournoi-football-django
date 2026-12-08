from django.test import TestCase

from apps.tournoi.models import NOM_EQUIPE_DEJA_PRIS, Equipe
from apps.tournoi.serializers import EquipeSerializer


class EquipeSerializerTests(TestCase):
    def test_exposes_id_name_and_city(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")

        self.assertEqual(EquipeSerializer(equipe).data, {"id": equipe.pk, "nom": "Cavigal", "ville": "Nice"})

    def test_valid_data_creates_a_team(self):
        serializer = EquipeSerializer(data={"nom": "  Cavigal ", "ville": "Nice"})

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.save().nom, "Cavigal")

    def test_name_longer_than_50_characters_is_rejected(self):
        serializer = EquipeSerializer(data={"nom": "x" * 51, "ville": "Nice"})

        self.assertFalse(serializer.is_valid())
        self.assertIn("nom", serializer.errors)

    def test_model_rules_apply_through_the_api(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")
        serializer = EquipeSerializer(data={"nom": "CAVIGAL", "ville": "Nice"})

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors, {"nom": [NOM_EQUIPE_DEJA_PRIS]})

    def test_partial_update_keeps_the_other_fields(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        serializer = EquipeSerializer(equipe, data={"ville": "Antibes"}, partial=True)

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        equipe.refresh_from_db()
        self.assertEqual((equipe.nom, equipe.ville), ("Cavigal", "Antibes"))
