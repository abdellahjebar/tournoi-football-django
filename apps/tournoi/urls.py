from django.urls import path

from . import views

app_name = "tournoi"

urlpatterns = [
    path("equipes/", views.EquipeListCreateView.as_view(), name="equipes"),
    path("joueurs/", views.JoueurListCreateView.as_view(), name="joueurs"),
    path("joueurs/<int:pk>/equipe/", views.JoueurEquipeView.as_view(), name="joueur-equipe"),
]
