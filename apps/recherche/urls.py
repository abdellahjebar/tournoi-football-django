from django.urls import path

from . import views

app_name = "recherche"

urlpatterns = [
    path("recherche/", views.RechercheView.as_view(), name="recherche"),
]
