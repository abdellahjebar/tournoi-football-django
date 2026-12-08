from django.urls import path

from . import views

app_name = "tournoi"

urlpatterns = [
    path("equipes/", views.EquipeListCreateView.as_view(), name="equipes"),
]
