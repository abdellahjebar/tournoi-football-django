"""REST API of the tournament. Routes are registered in config/api_urls.py."""

from drf_spectacular.utils import extend_schema, extend_schema_view, inline_serializer
from rest_framework import mixins, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from .filters import ButFilter, EquipeFilter, JoueurFilter, MatchFilter
from .models import But, Equipe, Joueur, Match
from .serializers import (
    ButeurSerializer,
    ButSerializer,
    ClassementSerializer,
    EquipeSerializer,
    JoueurSerializer,
    MatchSerializer,
)


@extend_schema_view(
    list=extend_schema(summary="Lister les équipes"),
    create=extend_schema(summary="Créer une équipe"),
    retrieve=extend_schema(summary="Consulter une équipe"),
    update=extend_schema(summary="Modifier une équipe"),
    partial_update=extend_schema(summary="Modifier une partie d'une équipe"),
    destroy=extend_schema(
        summary="Supprimer une équipe",
        description="Ses joueurs deviennent sans équipe. Refusé (409) si l'équipe a des matchs.",
    ),
)
@extend_schema(tags=["Équipes"])
class EquipeViewSet(viewsets.ModelViewSet):
    queryset = Equipe.objects.avec_effectif().select_related("capitaine")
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

    @extend_schema(
        summary="Classement des équipes",
        description="Trié par points, puis par buts marqués. Calculé à partir des matchs joués.",
        responses=ClassementSerializer(many=True),
    )
    @action(detail=False, methods=["get"], filter_backends=[], pagination_class=None)
    def classement(self, request: Request) -> Response:
        return Response(ClassementSerializer(Equipe.objects.classement(), many=True).data)


@extend_schema_view(
    list=extend_schema(summary="Lister les joueurs"),
    create=extend_schema(summary="Créer un joueur"),
    retrieve=extend_schema(summary="Consulter un joueur"),
    update=extend_schema(summary="Modifier un joueur"),
    partial_update=extend_schema(summary="Modifier une partie d'un joueur"),
    destroy=extend_schema(
        summary="Supprimer un joueur",
        description="Refusé (409) si le joueur a marqué : ses buts comptent dans les matchs.",
    ),
)
@extend_schema(tags=["Joueurs"])
class JoueurViewSet(viewsets.ModelViewSet):
    queryset = Joueur.objects.select_related("equipe")
    serializer_class = JoueurSerializer
    filterset_class = JoueurFilter
    search_fields = ("nom",)
    ordering_fields = ("nom", "poste")

    @extend_schema(
        summary="Classement des buteurs",
        description="Les joueurs qui ont marqué, du plus grand nombre de buts au plus petit, puis par nom.",
        responses=ButeurSerializer(many=True),
    )
    @action(detail=False, methods=["get"], filter_backends=[])
    def buteurs(self, request: Request) -> Response:
        page = self.paginate_queryset(Joueur.objects.buteurs())
        return self.get_paginated_response(ButeurSerializer(page, many=True).data)


CALENDRIER_GENERE = inline_serializer("CalendrierGenere", fields={"matchs_ajoutes": serializers.IntegerField()})


@extend_schema_view(
    list=extend_schema(summary="Lister les matchs"),
    create=extend_schema(summary="Créer un match"),
    retrieve=extend_schema(summary="Consulter un match"),
    update=extend_schema(summary="Modifier un match"),
    partial_update=extend_schema(summary="Modifier une partie d'un match (par exemple saisir le score)"),
    destroy=extend_schema(summary="Supprimer un match"),
)
@extend_schema(tags=["Matchs"])
class MatchViewSet(viewsets.ModelViewSet):
    queryset = Match.objects.select_related("equipe_domicile", "equipe_exterieur").prefetch_related("buts__joueur")
    serializer_class = MatchSerializer
    filterset_class = MatchFilter
    search_fields = ("equipe_domicile__nom", "equipe_exterieur__nom")
    ordering_fields = ("date",)

    @extend_schema(
        summary="Générer les matchs manquants",
        description="Ajoute les matchs pour que chaque équipe rencontre chaque autre une fois. "
        "Les matchs existants sont conservés ; relancer n'ajoute rien.",
        request=None,
        responses={status.HTTP_201_CREATED: CALENDRIER_GENERE, status.HTTP_200_OK: CALENDRIER_GENERE},
    )
    @action(detail=False, methods=["post"])
    def generer(self, request: Request) -> Response:
        ajoutes = Match.objects.generer_calendrier()
        return Response({"matchs_ajoutes": ajoutes}, status=status.HTTP_201_CREATED if ajoutes else status.HTTP_200_OK)


@extend_schema_view(
    list=extend_schema(summary="Lister les buts"),
    create=extend_schema(
        summary="Ajouter un but",
        description="Le match doit être joué, le buteur jouer dans l'une des deux équipes, "
        "et l'équipe ne pas avoir déjà autant de buteurs que de buts.",
    ),
    retrieve=extend_schema(summary="Consulter un but"),
    destroy=extend_schema(summary="Supprimer un but"),
)
@extend_schema(tags=["Buts"])
class ButViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Goals link a match and its scorers (many-to-many). A wrong goal is deleted, not edited."""

    queryset = But.objects.select_related("joueur", "equipe")
    serializer_class = ButSerializer
    filterset_class = ButFilter
    ordering_fields = ("minute",)
