import django_filters
from django.db.models import Q, QuerySet
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema_field

from .models import But, Equipe, Joueur, Match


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


class ButFilter(django_filters.FilterSet):
    class Meta:
        model = But
        fields = ("match", "joueur", "equipe")


class MatchFilter(django_filters.FilterSet):
    equipe = django_filters.ModelChoiceFilter(
        queryset=Equipe.objects.all(),
        method="filtrer_equipe",
        help_text="Matchs de cette équipe, à domicile ou à l'extérieur.",
    )
    joue = django_filters.BooleanFilter(
        method="filtrer_joue", help_text="true : matchs joués ; false : matchs à jouer."
    )

    class Meta:
        model = Match
        fields = ("equipe", "joue")

    @extend_schema_field(OpenApiTypes.INT)
    def filtrer_equipe(self, queryset: QuerySet[Match], name: str, equipe: Equipe) -> QuerySet[Match]:
        return queryset.filter(Q(equipe_domicile=equipe) | Q(equipe_exterieur=equipe))

    def filtrer_joue(self, queryset: QuerySet[Match], name: str, joue: bool) -> QuerySet[Match]:
        return queryset.joues() if joue else queryset.a_jouer()
