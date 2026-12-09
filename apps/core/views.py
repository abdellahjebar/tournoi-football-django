import json
import logging
from types import SimpleNamespace
from typing import Any

from django.conf import settings
from django.core.paginator import Paginator
from django.db import DatabaseError, connection
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.views.generic import TemplateView

from apps.recherche.services import etat_recherche

from .forms import CatalogueForm
from .querystring import segmented_options

logger = logging.getLogger(__name__)


class CatalogueView(TemplateView):
    """Every derived component with its variants. Development only (settings.UI_CATALOGUE)."""

    template_name = "core/catalogue.html"

    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        if not settings.UI_CATALOGUE:
            raise Http404
        return super().dispatch(request, *args, **kwargs)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        icons_file = settings.BASE_DIR / "frontend" / "icons.json"
        context["icon_names"] = json.loads(icons_file.read_text(encoding="utf-8"))["icons"]
        context["form_empty"] = CatalogueForm(auto_id="vide-%s")
        context["form_errors"] = CatalogueForm({"nom": "", "poste": "M"}, auto_id="erreur-%s")
        context["form_errors"].is_valid()
        pages = Paginator(range(200), 20)
        context["pages"] = [pages.get_page(1), pages.get_page(5), pages.get_page(10)]
        # A played match for the result component, without touching the database.
        context["match_exemple"] = SimpleNamespace(
            equipe_domicile=SimpleNamespace(nom="OGC Nice"),
            equipe_exterieur=SimpleNamespace(nom="AS Monaco"),
            buts_domicile=2,
            buts_exterieur=1,
        )
        context["segmented"] = segmented_options(
            self.request, "exemple", [("a", "Option A"), ("b", "Option B"), ("c", "Option C")], "Toutes"
        )
        return context


@never_cache
@require_GET
def health(request: HttpRequest) -> JsonResponse:
    """Liveness and readiness probe used by Docker and monitoring.

    Returns 200 when the database answers, 503 otherwise, so an orchestrator can stop
    routing traffic to an instance that cannot serve requests. Elasticsearch is reported
    but never fails the check: the application works without it (ADR 0007).
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Health check failed: database unreachable")
        return JsonResponse({"status": "error", "database": "unreachable"}, status=503)
    return JsonResponse({"status": "ok", "database": "ok", "search": etat_recherche()})
