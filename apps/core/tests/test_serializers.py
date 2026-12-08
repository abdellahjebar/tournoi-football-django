from django.test import TestCase
from rest_framework import serializers

from apps.core.serializers import ModelCleanSerializerMixin
from apps.tournoi.models import SCORE_INCOMPLET, Equipe, Match


class MatchMinimal(ModelCleanSerializerMixin, serializers.ModelSerializer):
    class Meta:
        model = Match
        fields = ("equipe_domicile", "equipe_exterieur", "buts_domicile", "buts_exterieur")


class ModelCleanSerializerMixinTests(TestCase):
    def test_model_error_on_no_field_is_filed_under_non_field_errors(self):
        nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")

        serializer = MatchMinimal(data={"equipe_domicile": nice.pk, "equipe_exterieur": antibes.pk, "buts_domicile": 1})

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors, {"non_field_errors": [SCORE_INCOMPLET]})
