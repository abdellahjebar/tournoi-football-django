from django.apps import AppConfig


class TournoiConfig(AppConfig):
    """The tournament domain: teams, players, matches and standings."""

    name = "apps.tournoi"
    label = "tournoi"
    verbose_name = "Tournoi"
