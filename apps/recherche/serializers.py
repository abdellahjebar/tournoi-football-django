"""Query parameters and results of the search API."""

from typing import Any

from rest_framework import serializers

from apps.tournoi.models import Poste

LONGUEUR_MAX_RECHERCHE = 100


class RechercheEquipesParametres(serializers.Serializer):
    q = serializers.CharField(
        max_length=LONGUEUR_MAX_RECHERCHE, help_text="Nom ou ville, même partiel, sans tenir compte des accents."
    )


class RechercheJoueursParametres(serializers.Serializer):
    q = serializers.CharField(
        required=False,
        allow_blank=True,
        max_length=LONGUEUR_MAX_RECHERCHE,
        help_text="Nom du joueur, poste ou nom de son équipe, même partiel.",
    )
    poste = serializers.ChoiceField(choices=Poste.choices, required=False, help_text="Garde un seul poste.")

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        if not attrs.get("q") and not attrs.get("poste"):
            raise serializers.ValidationError("Indiquer un texte à chercher (q) ou un poste.")
        return attrs


class EquipeTrouveeSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nom = serializers.CharField()
    ville = serializers.CharField()
    nom_surligne = serializers.CharField(help_text="Nom en HTML échappé, les parties trouvées entre <mark> et </mark>.")


class EquipeDuJoueurSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nom = serializers.CharField()


class JoueurTrouveSerializer(serializers.Serializer):
    id = serializers.IntegerField()
    nom = serializers.CharField()
    poste = serializers.ChoiceField(choices=Poste.choices)
    poste_libelle = serializers.CharField()
    equipe = EquipeDuJoueurSerializer(allow_null=True)
    nom_surligne = serializers.CharField(help_text="Nom en HTML échappé, les parties trouvées entre <mark> et </mark>.")
