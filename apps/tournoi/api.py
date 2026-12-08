"""REST API of the tournament. Routes are registered in config/api_urls.py."""

from django.db.models import Count
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from .filters import EquipeFilter, JoueurFilter
from .models import Equipe, Joueur
from .serializers import EquipeSerializer, JoueurSerializer


@extend_schema_view(
    list=extend_schema(summary="Lister les équipes"),
    create=extend_schema(summary="Créer une équipe"),
    retrieve=extend_schema(summary="Consulter une équipe"),
    update=extend_schema(summary="Modifier une équipe"),
    partial_update=extend_schema(summary="Modifier une partie d'une équipe"),
    destroy=extend_schema(summary="Supprimer une équipe (ses joueurs deviennent sans équipe)"),
)
@extend_schema(tags=["Équipes"])
class EquipeViewSet(viewsets.ModelViewSet):
    queryset = Equipe.objects.annotate(nb_joueurs=Count("joueurs"))
    serializer_class = EquipeSerializer
    filterset_class = EquipeFilter
    search_fields = ("nom",)
    ordering_fields = ("nom", "ville", "nb_joueurs")

    @extend_schema(summary="Lister les joueurs d'une équipe", responses=JoueurSerializer(many=True))
    @action(detail=True, methods=["get"], filter_backends=[], pagination_class=None)
    def joueurs(self, request: Request, pk: str | None = None) -> Response:
        equipe = self.get_object()
        serializer = JoueurSerializer(equipe.joueurs.select_related("equipe"), many=True)
        return Response(serializer.data)


@extend_schema_view(
    list=extend_schema(summary="Lister les joueurs"),
    create=extend_schema(summary="Créer un joueur"),
    retrieve=extend_schema(summary="Consulter un joueur"),
    update=extend_schema(summary="Modifier un joueur"),
    partial_update=extend_schema(summary="Modifier une partie d'un joueur"),
    destroy=extend_schema(summary="Supprimer un joueur"),
)
@extend_schema(tags=["Joueurs"])
class JoueurViewSet(viewsets.ModelViewSet):
    queryset = Joueur.objects.select_related("equipe")
    serializer_class = JoueurSerializer
    filterset_class = JoueurFilter
    search_fields = ("nom",)
    ordering_fields = ("nom", "poste")
