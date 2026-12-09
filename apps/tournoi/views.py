from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.db.models import Count, F, Q, QuerySet, Sum
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse_lazy
from django.views import View
from django.views.generic import CreateView, TemplateView

from apps.core.mixins import SearchPaginateMixin
from apps.core.querystring import list_return_url, segmented_options

from .forms import EquipeForm, JoueurEquipeForm, JoueurForm, MatchForm, MatchScoreForm
from .models import Equipe, Joueur, Match, Poste


class EquipeListCreateView(SearchPaginateMixin, SuccessMessageMixin, CreateView):
    """Teams page: the list (search by name, pagination) and the creation form.

    A valid form redirects to the list (POST, redirect, GET), so reloading the page
    never creates the team twice. An invalid form is shown again with its errors.
    """

    model = Equipe
    form_class = EquipeForm
    template_name = "tournoi/equipes.html"
    list_template_name = "tournoi/_equipes_liste.html"
    success_url = reverse_lazy("tournoi:equipes")
    success_message = "Équipe « %(nom)s » créée."

    def get_list_queryset(self) -> QuerySet[Equipe]:
        return Equipe.objects.avec_effectif()

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["max_joueurs"] = Equipe.MAX_JOUEURS
        return context


class JoueurListCreateView(SearchPaginateMixin, SuccessMessageMixin, CreateView):
    """Players page: the list (search by name, filter by position, pagination) and the creation form."""

    model = Joueur
    form_class = JoueurForm
    template_name = "tournoi/joueurs.html"
    list_template_name = "tournoi/_joueurs_liste.html"
    success_url = reverse_lazy("tournoi:joueurs")
    success_message = "Joueur « %(nom)s » créé."

    def get_list_queryset(self) -> QuerySet[Joueur]:
        return Joueur.objects.select_related("equipe")

    def filter_list(self, queryset: QuerySet[Joueur]) -> QuerySet[Joueur]:
        poste = self.request.GET.get("poste")
        return queryset.filter(poste=poste) if poste in Poste.values else queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["poste_options"] = segmented_options(self.request, "poste", Poste.choices, "Tous")
        context["filtre_actif"] = bool(context["query"]) or self.request.GET.get("poste") in Poste.values
        # Team list for the row dropdowns, loaded once for the whole page.
        context["equipes"] = list(Equipe.objects.avec_effectif())
        context["max_joueurs"] = Equipe.MAX_JOUEURS
        return context

    def form_valid(self, form: JoueurForm) -> HttpResponse:
        try:
            return super().form_valid(form)
        except ValidationError as error:
            # The team filled up between validation and saving (checked again under a lock).
            form.add_error(None, error)
            return self.form_invalid(form)


# Query parameters of the players list kept when coming back to it.
RETOUR_PARAMETRES = ("q", "poste", "page")


class JoueurEquipeView(View):
    """Changes a player's team from the players list, then goes back to the same list page."""

    http_method_names = ("post",)

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        joueur = get_object_or_404(Joueur, pk=pk)
        nom = joueur.nom
        form = JoueurEquipeForm(request.POST, instance=joueur)
        try:
            if not form.is_valid():
                raise ValidationError([message for erreurs in form.errors.values() for message in erreurs])
            joueur = form.save()
        except ValidationError as error:
            # Invalid choice, or the team filled up between validation and saving.
            messages.error(request, " ".join(error.messages))
        else:
            if joueur.equipe is None:
                messages.success(request, f"{nom} n'a plus d'équipe.")
            else:
                messages.success(request, f"{nom} affecté à {joueur.equipe.nom}.")
        return redirect(list_return_url("tournoi:joueurs", request.POST.get("retour", ""), RETOUR_PARAMETRES))


class AccueilView(TemplateView):
    """Home page: a summary of the tournament (key figures, progress, podium, latest results).

    A handful of queries whatever the size of the tournament: counts, one aggregate over
    the matches, the top of the standings and the five latest results.
    """

    template_name = "tournoi/accueil.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        matchs = Match.objects.aggregate(
            total=Count("pk"),
            joues=Count("pk", filter=Q(buts_domicile__isnull=False)),
            buts=Sum(F("buts_domicile") + F("buts_exterieur")),
        )
        context["nb_equipes"] = Equipe.objects.count()
        context["nb_joueurs"] = Joueur.objects.count()
        context["matchs"] = {**matchs, "a_jouer": matchs["total"] - matchs["joues"], "buts": matchs["buts"] or 0}
        # The top three of the standings, among the teams that have played.
        context["podium"] = [equipe for equipe in Equipe.objects.classement()[:3] if equipe.joues]
        context["derniers_resultats"] = list(
            Match.objects.joues()
            .select_related("equipe_domicile", "equipe_exterieur")
            .order_by(F("date").desc(nulls_last=True), "-pk")[:5]
        )
        return context


# Filter of the matches list by state: ?statut=a-jouer or ?statut=joues.
STATUTS = (("a-jouer", "À jouer"), ("joues", "Joués"))
MATCH_RETOUR_PARAMETRES = ("statut", "equipe", "page")


class MatchListCreateView(SearchPaginateMixin, CreateView):
    """Matches page: the list (by state, by team, pagination), the creation form and the calendar button.

    Each row has its score form (MatchScoreView). Matches without a date come last.
    """

    model = Match
    form_class = MatchForm
    template_name = "tournoi/matchs.html"
    list_template_name = "tournoi/_matchs_liste.html"
    success_url = reverse_lazy("tournoi:matchs")
    search_field = None

    def get_list_queryset(self) -> QuerySet[Match]:
        return Match.objects.select_related("equipe_domicile", "equipe_exterieur")

    def equipe_filtree(self) -> int | None:
        valeur = self.request.GET.get("equipe", "")
        return int(valeur) if valeur.isdigit() else None

    def filter_list(self, queryset: QuerySet[Match]) -> QuerySet[Match]:
        statut = self.request.GET.get("statut")
        if statut == "a-jouer":
            queryset = queryset.a_jouer()
        elif statut == "joues":
            queryset = queryset.joues()
        equipe = self.equipe_filtree()
        if equipe is not None:
            queryset = queryset.filter(Q(equipe_domicile=equipe) | Q(equipe_exterieur=equipe))
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["statut_options"] = segmented_options(self.request, "statut", list(STATUTS), "Tous")
        context["equipes"] = list(Equipe.objects.all())
        context["equipe_active"] = self.equipe_filtree()
        context["filtre_actif"] = context["equipe_active"] is not None or self.request.GET.get("statut") in dict(
            STATUTS
        )
        return context

    def form_valid(self, form: MatchForm) -> HttpResponse:
        try:
            response = super().form_valid(form)
        except ValidationError as error:
            # The same pair was created meanwhile by another request (checked again by the database).
            form.add_error(None, error)
            return self.form_invalid(form)
        messages.success(self.request, f"Match {self.object.equipe_domicile} - {self.object.equipe_exterieur} ajouté.")
        return response


class MatchScoreView(View):
    """Saves or clears the score typed on a match's row, then goes back to the same list page."""

    http_method_names = ("post",)

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        match = get_object_or_404(Match.objects.select_related("equipe_domicile", "equipe_exterieur"), pk=pk)
        form = MatchScoreForm(request.POST, instance=match)
        if form.is_valid():
            match = form.save()
            if match.joue:
                messages.success(request, f"Score enregistré : {match}.")
            else:
                messages.success(
                    request, f"Score effacé : {match.equipe_domicile} - {match.equipe_exterieur} est à jouer."
                )
        else:
            messages.error(request, " ".join(message for erreurs in form.errors.values() for message in erreurs))
        return redirect(list_return_url("tournoi:matchs", request.POST.get("retour", ""), MATCH_RETOUR_PARAMETRES))


class CalendrierView(View):
    """Adds the missing matches so that every team meets every other team once."""

    http_method_names = ("post",)

    def post(self, request: HttpRequest) -> HttpResponse:
        ajoutes = Match.objects.generer_calendrier()
        if ajoutes:
            s = "s" if ajoutes > 1 else ""
            messages.success(request, f"{ajoutes} match{s} ajouté{s} au calendrier.")
        elif Equipe.objects.count() < 2:
            messages.warning(request, "Il faut au moins deux équipes pour générer le calendrier.")
        else:
            messages.info(request, "Aucun match à ajouter : toutes les rencontres sont déjà programmées.")
        return redirect("tournoi:matchs")


# Abbreviated columns of the standings, explained in the legend under the table.
COLONNES_CLASSEMENT = (
    ("J", "Matchs joués"),
    ("G", "Gagnés"),
    ("N", "Nuls"),
    ("P", "Perdus"),
    ("BP", "Buts marqués"),
    ("BC", "Buts reçus"),
    ("Diff", "Différence de buts"),
    ("Pts", "Points"),
)


class ClassementView(TemplateView):
    """Standings: every team, by points then goals scored, computed from the scores in one query (ADR 0004)."""

    template_name = "tournoi/classement.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["classement"] = list(Equipe.objects.classement())
        context["aucun_match_joue"] = not any(equipe.joues for equipe in context["classement"])
        context["regle"] = (
            f"Victoire {Match.POINTS_VICTOIRE} points, match nul {Match.POINTS_NUL}, défaite {Match.POINTS_DEFAITE}. "
            "À égalité de points, l'équipe qui a marqué le plus de buts passe devant."
        )
        context["colonnes"] = COLONNES_CLASSEMENT
        return context
