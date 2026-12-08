import django_filters

from .models import Equipe, Joueur


class EquipeFilter(django_filters.FilterSet):
    ville = django_filters.CharFilter(lookup_expr="iexact", help_text="Ville exacte, sans tenir compte des majuscules.")

    class Meta:
        model = Equipe
        fields = ("ville",)


class JoueurFilter(django_filters.FilterSet):
    sans_equipe = django_filters.BooleanFilter(
        field_name="equipe", lookup_expr="isnull", help_text="true : joueurs sans équipe ; false : joueurs affectés."
    )

    class Meta:
        model = Joueur
        fields = ("equipe", "poste", "sans_equipe")
