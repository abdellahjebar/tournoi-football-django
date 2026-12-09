from django.apps import AppConfig


class RechercheConfig(AppConfig):
    """Search over teams and players with Elasticsearch (ADR 0007). The database stays the source of truth."""

    name = "apps.recherche"
    verbose_name = "Recherche"
