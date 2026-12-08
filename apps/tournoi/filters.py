import django_filters

from .models import Equipe


class EquipeFilter(django_filters.FilterSet):
    ville = django_filters.CharFilter(lookup_expr="iexact", help_text="Ville exacte, sans tenir compte des majuscules.")

    class Meta:
        model = Equipe
        fields = ("ville",)
