from rest_framework import serializers

from apps.core.serializers import ModelCleanSerializerMixin

from .models import Equipe, Joueur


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
