from django.contrib import messages
from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.db.models import QuerySet
from django.http import HttpRequest, HttpResponse, QueryDict
from django.shortcuts import get_object_or_404, redirect
from django.urls import reverse, reverse_lazy
from django.utils.http import urlencode
from django.views import View
from django.views.generic import CreateView

from apps.core.mixins import SearchPaginateMixin
from apps.core.querystring import segmented_options

from .forms import EquipeForm, JoueurEquipeForm, JoueurForm
from .models import Equipe, Joueur, Poste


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
        return redirect(self.retour(request))

    @staticmethod
    def retour(request: HttpRequest) -> str:
        """The players list with the search, filter and page the form came from.

        The form sends only the list's query string; the address itself is always
        built from this site's route, so the redirect can never leave the site.
        """
        filtres = QueryDict(request.POST.get("retour", ""))
        gardes = {cle: filtres[cle] for cle in RETOUR_PARAMETRES if filtres.get(cle)}
        url = reverse("tournoi:joueurs")
        return f"{url}?{urlencode(gardes)}" if gardes else url
