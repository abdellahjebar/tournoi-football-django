import logging

from django.conf import settings
from django.db import DatabaseError, connection
from django.http import Http404, HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET
from django.views.generic import TemplateView

logger = logging.getLogger(__name__)


class HomeView(TemplateView):
    template_name = "core/home.html"


class CatalogueView(TemplateView):
    """Every derived component with its variants. Development only (settings.UI_CATALOGUE)."""

    template_name = "core/catalogue.html"

    def dispatch(self, request: HttpRequest, *args, **kwargs) -> HttpResponse:
        if not settings.UI_CATALOGUE:
            raise Http404
        return super().dispatch(request, *args, **kwargs)


@never_cache
@require_GET
def health(request: HttpRequest) -> JsonResponse:
    """Liveness and readiness probe used by Docker and monitoring.

    Returns 200 when the database answers, 503 otherwise, so an orchestrator can stop
    routing traffic to an instance that cannot serve requests.
    """
    try:
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
    except DatabaseError:
        logger.exception("Health check failed: database unreachable")
        return JsonResponse({"status": "error", "database": "unreachable"}, status=503)
    return JsonResponse({"status": "ok", "database": "ok"})
