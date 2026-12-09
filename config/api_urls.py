"""Every REST API route, under /api/. Each app registers its viewsets here."""

from django.urls import path
from rest_framework.routers import DefaultRouter

from apps.recherche.api import RechercheEquipesView, RechercheJoueursView
from apps.tournoi.api import ButViewSet, EquipeViewSet, JoueurViewSet, MatchViewSet

app_name = "api"

router = DefaultRouter()
router.register("equipes", EquipeViewSet, basename="equipe")
router.register("joueurs", JoueurViewSet, basename="joueur")
router.register("matchs", MatchViewSet, basename="match")
router.register("buts", ButViewSet, basename="but")

urlpatterns = [
    path("recherche/equipes/", RechercheEquipesView.as_view(), name="recherche-equipes"),
    path("recherche/joueurs/", RechercheJoueursView.as_view(), name="recherche-joueurs"),
    *router.urls,
]
