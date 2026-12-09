from typing import Any

from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.db.models import Count, F, ProtectedError, Q, QuerySet, Sum
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.views import View
from django.views.generic import CreateView, DeleteView, TemplateView, UpdateView

from apps.core.exceptions import protected_message
from apps.core.mixins import SearchPaginateMixin
from apps.core.querystring import list_return_url, segmented_options
from apps.core.templatetags.ui import signe

from .forms import (
    ButForm,
    CapitaineForm,
    EquipeForm,
    JoueurEquipeForm,
    JoueurForm,
    MatchForm,
    MatchModificationForm,
    MatchScoreForm,
)
from .models import But, Equipe, Joueur, Match, Poste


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


class EquipeDetailView(SuccessMessageMixin, UpdateView):
    """A team: its standing, squad and captain, its matches, and the form to edit its name and city."""

    model = Equipe
    form_class = EquipeForm
    template_name = "tournoi/equipe.html"
    context_object_name = "equipe"
    success_message = "Équipe « %(nom)s » modifiée."

    def get_success_url(self) -> str:
        return reverse("tournoi:equipe", args=[self.object.pk])

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        # The standing is computed over all the teams (ADR 0004): the rank needs them all.
        equipe = self.object
        stats = next(e for e in Equipe.objects.classement() if e.pk == equipe.pk)
        joueurs = list(equipe.joueurs.all())
        context["stats"] = stats
        context["joueurs"] = joueurs
        context["capitaine_form"] = CapitaineForm(instance=Equipe.objects.get(pk=equipe.pk))
        context["matchs"] = [
            _match_vu_par(match, equipe)
            for match in Match.objects.filter(Q(equipe_domicile=equipe) | Q(equipe_exterieur=equipe)).select_related(
                "equipe_domicile", "equipe_exterieur"
            )
        ]
        context["max_joueurs"] = Equipe.MAX_JOUEURS
        context["bilan"] = {
            "resultats": f"{stats.victoires}{TIRET}{stats.nuls}{TIRET}{stats.defaites}",
            "joues": f"{stats.joues} match{pluriel(stats.joues)} joué{pluriel(stats.joues)}",
            "buts": f"{stats.buts_marques}{TIRET}{stats.buts_recus}",
            "difference": f"différence {signe(stats.difference)}",
        }
        context["suppression"] = _suppression(stats, len(joueurs), len(context["matchs"]))
        return context


def pluriel(nombre: int) -> str:
    return "s" if nombre > 1 else ""


def _suppression(equipe: Equipe, nb_joueurs: int, nb_matchs: int) -> dict[str, Any]:
    """What the deletion dialog says: refused while the team has matches (PROTECT)."""
    if nb_matchs:
        return {
            "possible": False,
            "titre": "Suppression impossible",
            "texte": f"{equipe.nom} a {nb_matchs} match{pluriel(nb_matchs)} : "
            "une équipe qui a des matchs ne peut pas être supprimée.",
        }
    texte = "Cette action est définitive."
    if nb_joueurs == 1:
        texte = f"Son joueur restera inscrit, sans équipe. {texte}"
    elif nb_joueurs:
        texte = f"Ses {nb_joueurs} joueurs resteront inscrits, sans équipe. {texte}"
    return {"possible": True, "titre": f"Supprimer {equipe.nom} ?", "texte": texte}


TIRET = " \N{EN DASH} "
RESULTATS = {1: ("Victoire", "V"), 0: ("Nul", "N"), -1: ("Défaite", "D")}


def _match_vu_par(match: Match, equipe: Equipe) -> dict[str, Any]:
    """A match from the team's side: opponent, venue, its goals first, and the result."""
    domicile = match.equipe_domicile_id == equipe.pk
    vu = {
        "match": match,
        "adversaire": match.equipe_exterieur if domicile else match.equipe_domicile,
        "lieu": "Domicile" if domicile else "Extérieur",
        "resultat": None,
    }
    if match.joue:
        pour, contre = (
            (match.buts_domicile, match.buts_exterieur) if domicile else (match.buts_exterieur, match.buts_domicile)
        )
        vu.update(pour=pour, contre=contre, resultat=RESULTATS[(pour > contre) - (pour < contre)])
    return vu


class EquipeCapitaineView(View):
    """Names the captain from the team page, then goes back to it."""

    http_method_names = ("post",)

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        equipe = get_object_or_404(Equipe, pk=pk)
        form = CapitaineForm(request.POST, instance=equipe)
        if form.is_valid():
            form.save()
            capitaine = form.cleaned_data["capitaine"]
            texte = (
                f"{capitaine.nom} est capitaine de {equipe.nom}."
                if capitaine
                else f"{equipe.nom} n'a plus de capitaine."
            )
            messages.success(request, texte)
        else:
            messages.error(request, " ".join(form.errors["capitaine"]))
        return redirect("tournoi:equipe", pk=equipe.pk)


class EquipeSuppressionView(DeleteView):
    """Deletes a team after confirmation: a dialog on the team page, this page without JavaScript.

    A team that has matches cannot be deleted (PROTECT): the team page says why.
    Its players stay, without a team.
    """

    model = Equipe
    template_name = "tournoi/equipe_supprimer.html"
    context_object_name = "equipe"
    success_url = reverse_lazy("tournoi:equipes")

    def form_valid(self, form: Any) -> HttpResponse:
        equipe = self.object
        try:
            equipe.delete()
        except ProtectedError as erreur:
            messages.error(self.request, protected_message(erreur))
            return redirect("tournoi:equipe", pk=equipe.pk)
        messages.success(self.request, f"Équipe « {equipe.nom} » supprimée.")
        return redirect(self.success_url)


class JoueurListCreateView(SearchPaginateMixin, SuccessMessageMixin, CreateView):
    """Players page: the list (search by name, filter by position, pagination) and the creation form."""

    model = Joueur
    form_class = JoueurForm
    template_name = "tournoi/joueurs.html"
    list_template_name = "tournoi/_joueurs_liste.html"
    success_url = reverse_lazy("tournoi:joueurs")
    success_message = "Joueur « %(nom)s » créé."

    def get_list_queryset(self) -> QuerySet[Joueur]:
        # Django leaves Meta.ordering out of aggregate queries, so the order is restated here.
        return (
            Joueur.objects.select_related("equipe")
            .annotate(nb_buts=Count("buts"))
            .order_by(*Joueur._meta.ordering, "pk")
        )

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
        # What the shared deletion dialog says for each row (the link that opens it carries the text).
        for joueur in context["page_obj"]:
            joueur.suppression = _suppression_joueur(joueur, joueur.nb_buts)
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


def _suppression_joueur(joueur: Joueur, nb_buts: int) -> dict[str, Any]:
    """What the deletion dialog says: refused for a scorer (PROTECT keeps the goals right)."""
    if nb_buts:
        return {
            "possible": False,
            "titre": "Suppression impossible",
            "texte": f"{joueur.nom} a marqué {nb_buts} but{pluriel(nb_buts)} : un buteur ne peut pas être supprimé.",
        }
    texte = "Cette action est définitive."
    if joueur.equipe is not None and joueur.equipe.capitaine_id == joueur.pk:
        texte = f"{joueur.equipe.nom} n'aura plus de capitaine. {texte}"
    return {"possible": True, "titre": f"Supprimer {joueur.nom} ?", "texte": texte}


class RetourListeMixin:
    """Pages opened from a list's rows: they go back to the same list page, filters included.

    The list's query string travels in a « retour » parameter (GET on the link, POST in the form);
    only the list's known parameters are kept (list_return_url).
    """

    request: HttpRequest
    liste_route = "tournoi:joueurs"
    liste_parametres: tuple[str, ...] = RETOUR_PARAMETRES

    def retour(self) -> str:
        return self.request.POST.get("retour") or self.request.GET.get("retour", "")

    def get_success_url(self) -> str:
        return list_return_url(self.liste_route, self.retour(), self.liste_parametres)

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)  # type: ignore[misc]
        context["retour"] = self.retour()
        context["retour_url"] = self.get_success_url()
        return context


class JoueurModificationView(RetourListeMixin, SuccessMessageMixin, UpdateView):
    """Edits a player (name, position, team), opened from the « ⋯ » menu of the players list."""

    model = Joueur
    form_class = JoueurForm
    template_name = "tournoi/joueur_modifier.html"
    context_object_name = "joueur"
    success_message = "Joueur « %(nom)s » modifié."

    def form_valid(self, form: JoueurForm) -> HttpResponse:
        try:
            return super().form_valid(form)
        except ValidationError as error:
            # The team filled up between validation and saving (checked again under a lock).
            form.add_error(None, error)
            return self.form_invalid(form)


class JoueurSuppressionView(RetourListeMixin, DeleteView):
    """Deletes a player after confirmation: the shared dialog of the list, this page without JavaScript.

    A scorer cannot be deleted (PROTECT): the list's dialog says why, and so does this page.
    """

    model = Joueur
    template_name = "tournoi/joueur_supprimer.html"
    context_object_name = "joueur"

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["suppression"] = _suppression_joueur(self.object, self.object.buts.count())
        return context

    def form_valid(self, form: Any) -> HttpResponse:
        joueur = self.object
        try:
            joueur.delete()
        except ProtectedError as erreur:
            messages.error(self.request, protected_message(erreur))
        else:
            messages.success(self.request, f"Joueur « {joueur.nom} » supprimé.")
        return redirect(self.get_success_url())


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
        # Django leaves Meta.ordering out of aggregate queries, so the order is restated here.
        return (
            Match.objects.select_related("equipe_domicile", "equipe_exterieur")
            .annotate(nb_buts=Count("buts"))
            .order_by(*Match._meta.ordering)
        )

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
        # What the shared deletion dialog says for each row (the link that opens it carries the text).
        for match in context["page_obj"]:
            match.suppression = _suppression_match(match, match.nb_buts)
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


def _affiche(match: Match) -> str:
    """The match with its score, such as « OGC Nice 2 - 1 AS Monaco » (an en dash), or without it if to play."""
    domicile, exterieur = match.equipe_domicile.nom, match.equipe_exterieur.nom
    if match.joue:
        return f"{domicile} {match.buts_domicile}{TIRET}{match.buts_exterieur} {exterieur}"
    return f"{domicile}{TIRET}{exterieur}"


def _suppression_match(match: Match, nb_buts: int) -> dict[str, Any]:
    """What the deletion dialog says: the score leaves the standings, the goals go with the match (CASCADE)."""
    phrases = []
    if match.joue:
        phrases.append("Son score sortira du classement.")
    if nb_buts == 1:
        phrases.append("Son but saisi sera supprimé aussi.")
    elif nb_buts:
        phrases.append(f"Ses {nb_buts} buts saisis seront supprimés aussi.")
    phrases.append("Cette action est définitive.")
    rencontre = f"{match.equipe_domicile.nom}{TIRET}{match.equipe_exterieur.nom}"
    return {"possible": True, "titre": f"Supprimer le match {rencontre} ?", "texte": " ".join(phrases)}


class MatchDetailView(SuccessMessageMixin, UpdateView):
    """A match's page: its scorers (add, remove), the edit form (teams, date, score) and the deletion."""

    model = Match
    form_class = MatchModificationForm
    template_name = "tournoi/match.html"
    context_object_name = "match"

    def get_queryset(self) -> QuerySet[Match]:
        return Match.objects.select_related("equipe_domicile", "equipe_exterieur")

    def get_object(self, queryset: QuerySet[Match] | None = None) -> Match:
        match = super().get_object(queryset)
        # Taken before the form runs: a rejected form may change the edited object, not the page header.
        self.entete = {
            "titre": _affiche(match),
            "rencontre": f"{match.equipe_domicile.nom}{TIRET}{match.equipe_exterieur.nom}",
            "date": match.date,
            "joue": match.joue,
        }
        return match

    def get_success_url(self) -> str:
        return reverse("tournoi:match", args=[self.object.pk])

    def get_success_message(self, cleaned_data: dict[str, Any]) -> str:
        return f"Match modifié : {_affiche(self.object)}."

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        match = Match.objects.select_related("equipe_domicile", "equipe_exterieur").get(pk=self.object.pk)
        buts = list(match.buts.select_related("joueur", "equipe"))
        context["entete"] = self.entete
        context["score_champs"] = (context["form"]["buts_domicile"], context["form"]["buts_exterieur"])
        context["buts"] = buts
        context["but_form"] = ButForm(match=match)
        context["saisie"] = _saisie_buts(match, buts)
        context["suppression"] = _suppression_match(match, len(buts))
        return context

    def form_valid(self, form: MatchModificationForm) -> HttpResponse:
        try:
            return super().form_valid(form)
        except ValidationError as error:
            # The same pair was created meanwhile by another request (checked again by the database).
            form.add_error(None, error)
            return self.form_invalid(form)


def _saisie_buts(match: Match, buts: list[But]) -> dict[str, Any]:
    """Where the scorers stand: per team, the goals with a scorer out of the score."""
    if not match.joue:
        return {"ouverte": False, "texte": "Saisissez d'abord le score du match : les buteurs viennent ensuite."}
    equipes = []
    for equipe, score in (
        (match.equipe_domicile, match.buts_domicile),
        (match.equipe_exterieur, match.buts_exterieur),
    ):
        saisis = sum(1 for but in buts if but.equipe_id == equipe.pk)
        equipes.append({"nom": equipe.nom, "saisis": saisis, "score": score})
    restants = sum(equipe["score"] - equipe["saisis"] for equipe in equipes)
    if not restants:
        texte = "Chaque but a son buteur." if buts else "Aucun but dans ce match."
        return {"ouverte": False, "texte": texte, "equipes": equipes}
    return {"ouverte": True, "equipes": equipes}


class ButAjoutView(View):
    """Adds a goal from the match page, then goes back to it."""

    http_method_names = ("post",)

    def post(self, request: HttpRequest, pk: int) -> HttpResponse:
        match = get_object_or_404(Match.objects.select_related("equipe_domicile", "equipe_exterieur"), pk=pk)
        form = ButForm(request.POST, match=match)
        try:
            if not form.is_valid():
                raise ValidationError([message for erreurs in form.errors.values() for message in erreurs])
            but = form.save()
        except ValidationError as error:
            # Invalid choice, or the last goal got its scorer meanwhile (checked again under a lock).
            messages.error(request, " ".join(error.messages))
        else:
            messages.success(request, f"But de {but.joueur.nom} ({but.minute}e) ajouté.")
        return redirect("tournoi:match", pk=match.pk)


class ButSuppressionView(View):
    """Removes a goal from the match page (a wrong goal is removed, then entered again)."""

    http_method_names = ("post",)

    def post(self, request: HttpRequest, pk: int, but_pk: int) -> HttpResponse:
        but = get_object_or_404(But.objects.select_related("joueur"), pk=but_pk, match_id=pk)
        but.delete()
        messages.success(request, f"But de {but.joueur.nom} ({but.minute}e) retiré.")
        return redirect("tournoi:match", pk=pk)


class MatchSuppressionView(RetourListeMixin, DeleteView):
    """Deletes a match after confirmation: a dialog on the list or the match page, this page without JavaScript.

    Its goals go with it; its score leaves the standings.
    """

    model = Match
    template_name = "tournoi/match_supprimer.html"
    context_object_name = "match"
    liste_route = "tournoi:matchs"
    liste_parametres = MATCH_RETOUR_PARAMETRES

    def get_queryset(self) -> QuerySet[Match]:
        return Match.objects.select_related("equipe_domicile", "equipe_exterieur")

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        context["suppression"] = _suppression_match(self.object, self.object.buts.count())
        return context

    def form_valid(self, form: Any) -> HttpResponse:
        rencontre = _affiche(self.object)
        self.object.delete()
        messages.success(self.request, f"Match supprimé : {rencontre}.")
        return redirect(self.get_success_url())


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
        context["buteurs"] = _rangs(list(Joueur.objects.buteurs()[:BUTEURS_AFFICHES]))
        return context


# Scorers shown under the standings (the API gives the full ranking).
BUTEURS_AFFICHES = 10


def _rangs(buteurs: list[Joueur]) -> list[Joueur]:
    """Ranks the scorers: the same number of goals, the same rank (1, 2, 2, 4)."""
    for position, joueur in enumerate(buteurs, start=1):
        precedent = buteurs[position - 2] if position > 1 else None
        joueur.rang = precedent.rang if precedent and precedent.nb_buts == joueur.nb_buts else position
    return buteurs
