"""Search API (ADR 0007): results come from Elasticsearch, or a 503 when it is unavailable."""

from collections.abc import Callable

from drf_spectacular.utils import OpenApiResponse, extend_schema
from rest_framework import exceptions, generics, serializers
from rest_framework.response import Response

from .serializers import (
    EquipeTrouveeSerializer,
    JoueurTrouveSerializer,
    RechercheEquipesParametres,
    RechercheJoueursParametres,
)
from .services import RechercheIndisponible, Resultats, rechercher_equipes, rechercher_joueurs


class RechercheIndisponibleErreur(exceptions.APIException):
    status_code = 503
    default_code = "search_unavailable"
    default_detail = "La recherche est momentanément indisponible."


ERREUR_503 = OpenApiResponse(description="Elasticsearch n'est pas configuré ou ne répond pas.")


class RechercheView(generics.ListAPIView):
    """Validates the query parameters, then pages through the Elasticsearch results."""

    filter_backends = ()
    parametres_class: type[serializers.Serializer]
    rechercher: Callable[..., Resultats]

    def get_queryset(self) -> Resultats:
        parametres = self.parametres_class(data=self.request.query_params)
        parametres.is_valid(raise_exception=True)
        return self.rechercher(**parametres.validated_data)

    def handle_exception(self, exc: Exception) -> Response:
        if isinstance(exc, RechercheIndisponible):
            exc = RechercheIndisponibleErreur()
        return super().handle_exception(exc)


@extend_schema(
    tags=["Recherche"],
    summary="Chercher des équipes",
    description="Par nom ou ville, même partiel, avec une faute de frappe tolérée, sans tenir compte des accents.",
    parameters=[RechercheEquipesParametres],
    responses={200: EquipeTrouveeSerializer(many=True), 503: ERREUR_503},
)
class RechercheEquipesView(RechercheView):
    serializer_class = EquipeTrouveeSerializer
    parametres_class = RechercheEquipesParametres
    rechercher = staticmethod(rechercher_equipes)


@extend_schema(
    tags=["Recherche"],
    summary="Chercher des joueurs",
    description="Par nom, poste ou nom de l'équipe, et filtre facultatif sur un poste. Il faut q ou poste.",
    parameters=[RechercheJoueursParametres],
    responses={200: JoueurTrouveSerializer(many=True), 503: ERREUR_503},
)
class RechercheJoueursView(RechercheView):
    serializer_class = JoueurTrouveSerializer
    parametres_class = RechercheJoueursParametres
    rechercher = staticmethod(rechercher_joueurs)
