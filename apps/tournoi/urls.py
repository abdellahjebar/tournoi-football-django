from django.urls import path

from . import views

app_name = "tournoi"

urlpatterns = [
    path("", views.AccueilView.as_view(), name="accueil"),
    path("equipes/", views.EquipeListCreateView.as_view(), name="equipes"),
    path("equipes/<int:pk>/", views.EquipeDetailView.as_view(), name="equipe"),
    path("equipes/<int:pk>/capitaine/", views.EquipeCapitaineView.as_view(), name="equipe-capitaine"),
    path("equipes/<int:pk>/supprimer/", views.EquipeSuppressionView.as_view(), name="equipe-supprimer"),
    path("joueurs/", views.JoueurListCreateView.as_view(), name="joueurs"),
    path("joueurs/<int:pk>/modifier/", views.JoueurModificationView.as_view(), name="joueur-modifier"),
    path("joueurs/<int:pk>/supprimer/", views.JoueurSuppressionView.as_view(), name="joueur-supprimer"),
    path("joueurs/<int:pk>/equipe/", views.JoueurEquipeView.as_view(), name="joueur-equipe"),
    path("matchs/", views.MatchListCreateView.as_view(), name="matchs"),
    path("matchs/calendrier/", views.CalendrierView.as_view(), name="calendrier"),
    path("matchs/<int:pk>/", views.MatchDetailView.as_view(), name="match"),
    path("matchs/<int:pk>/supprimer/", views.MatchSuppressionView.as_view(), name="match-supprimer"),
    path("matchs/<int:pk>/buts/", views.ButAjoutView.as_view(), name="match-but"),
    path(
        "matchs/<int:pk>/buts/<int:but_pk>/supprimer/", views.ButSuppressionView.as_view(), name="match-but-supprimer"
    ),
    path("matchs/<int:pk>/score/", views.MatchScoreView.as_view(), name="match-score"),
    path("classement/", views.ClassementView.as_view(), name="classement"),
]
