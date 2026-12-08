"""Every REST API route, under /api/. Each app registers its viewsets here."""

from rest_framework.routers import DefaultRouter

from apps.tournoi.api import EquipeViewSet, JoueurViewSet

app_name = "api"

router = DefaultRouter()
router.register("equipes", EquipeViewSet, basename="equipe")
router.register("joueurs", JoueurViewSet, basename="joueur")

urlpatterns = router.urls
