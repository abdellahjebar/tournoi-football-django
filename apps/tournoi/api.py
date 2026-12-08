"""REST API of the tournament. Routes are registered in config/api_urls.py."""

from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets

from .filters import EquipeFilter
from .models import Equipe
from .serializers import EquipeSerializer


@extend_schema_view(
    list=extend_schema(summary="Lister les équipes"),
    create=extend_schema(summary="Créer une équipe"),
    retrieve=extend_schema(summary="Consulter une équipe"),
    update=extend_schema(summary="Modifier une équipe"),
    partial_update=extend_schema(summary="Modifier une partie d'une équipe"),
    destroy=extend_schema(summary="Supprimer une équipe"),
)
@extend_schema(tags=["Équipes"])
class EquipeViewSet(viewsets.ModelViewSet):
    queryset = Equipe.objects.all()
    serializer_class = EquipeSerializer
    filterset_class = EquipeFilter
    search_fields = ("nom",)
    ordering_fields = ("nom", "ville")
