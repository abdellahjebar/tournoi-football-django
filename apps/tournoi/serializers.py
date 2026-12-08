from typing import ClassVar

from rest_framework import serializers

from apps.core.serializers import ModelCleanSerializerMixin

from .models import Equipe, Joueur, Match


class EquipeSerializer(ModelCleanSerializerMixin, serializers.ModelSerializer):
    nb_joueurs = serializers.SerializerMethodField(help_text="Nombre de joueurs de l'équipe (11 au maximum).")

    class Meta:
        model = Equipe
        fields = ("id", "nom", "ville", "nb_joueurs")

    def get_nb_joueurs(self, equipe: Equipe) -> int:
        # Annotated by the viewset's queryset; counted directly for a team just created.
        annotated = getattr(equipe, "nb_joueurs", None)
        return annotated if annotated is not None else equipe.joueurs.count()


class JoueurSerializer(ModelCleanSerializerMixin, serializers.ModelSerializer):
    poste_libelle = serializers.CharField(source="get_poste_display", read_only=True)
    equipe_nom = serializers.CharField(source="equipe.nom", read_only=True, allow_null=True)

    class Meta:
        model = Joueur
        fields = ("id", "nom", "poste", "poste_libelle", "equipe", "equipe_nom")


class MatchSerializer(ModelCleanSerializerMixin, serializers.ModelSerializer):
    equipe_domicile_nom = serializers.CharField(source="equipe_domicile.nom", read_only=True)
    equipe_exterieur_nom = serializers.CharField(source="equipe_exterieur.nom", read_only=True)
    joue = serializers.BooleanField(read_only=True, help_text="Vrai quand le score est saisi.")

    class Meta:
        model = Match
        fields = (
            "id",
            "equipe_domicile",
            "equipe_domicile_nom",
            "buts_domicile",
            "buts_exterieur",
            "equipe_exterieur",
            "equipe_exterieur_nom",
            "date",
            "joue",
        )
        extra_kwargs: ClassVar[dict[str, dict[str, str]]] = {
            "buts_domicile": {"help_text": "Vide tant que le match n'est pas joué ; saisi avec buts_exterieur."},
            "buts_exterieur": {"help_text": "Vide tant que le match n'est pas joué ; saisi avec buts_domicile."},
        }


class ClassementSerializer(serializers.Serializer):
    """One row of the standings, computed by Equipe.objects.classement() (ADR 0004)."""

    rang = serializers.IntegerField(read_only=True, help_text="Les équipes à égalité partagent leur rang.")
    equipe = serializers.IntegerField(source="pk", read_only=True)
    nom = serializers.CharField(read_only=True)
    ville = serializers.CharField(read_only=True)
    joues = serializers.IntegerField(read_only=True)
    victoires = serializers.IntegerField(read_only=True)
    nuls = serializers.IntegerField(read_only=True)
    defaites = serializers.IntegerField(read_only=True)
    buts_marques = serializers.IntegerField(read_only=True)
    buts_recus = serializers.IntegerField(read_only=True)
    difference = serializers.IntegerField(read_only=True)
    points = serializers.IntegerField(read_only=True, help_text="3 par victoire, 1 par match nul, 0 par défaite.")
