from django.urls import path

from . import views

app_name = "core"

urlpatterns = [
    path("", views.HomeView.as_view(), name="home"),
    path("health/", views.health, name="health"),
    path("catalogue/", views.CatalogueView.as_view(), name="catalogue"),
]
