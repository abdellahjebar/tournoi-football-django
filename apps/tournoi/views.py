from django.contrib.messages.views import SuccessMessageMixin
from django.core.exceptions import ValidationError
from django.db.models import QuerySet
from django.http import HttpResponse
from django.urls import reverse_lazy
from django.views.generic import CreateView

from apps.core.mixins import SearchPaginateMixin
from apps.core.querystring import segmented_options

from .forms import EquipeForm, JoueurForm
from .models import Equipe, Joueur, Poste


class EquipeListCreateView(SearchPaginateMixin, SuccessMessageMixin, CreateView):
    """Teams page: the list (search by name, pagination) and the creation form.

    A valid form redirects to the list (POST, redirect, GET), so reloading the page
    never creates the team twice. An invalid form is shown again with its errors.
    """

    model = Equipe
    form_class = EquipeForm
    template_name = "tournoi/equipes.html"
    success_url = reverse_lazy("tournoi:equipes")
    success_message = "Équipe « %(nom)s » créée."

    def get_list_queryset(self) -> QuerySet[Equipe]:
        return Equipe.objects.all()


class JoueurListCreateView(SearchPaginateMixin, SuccessMessageMixin, CreateView):
    """Players page: the list (search by name, filter by position, pagination) and the creation form."""

    model = Joueur
    form_class = JoueurForm
    template_name = "tournoi/joueurs.html"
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
        return context

    def form_valid(self, form: JoueurForm) -> HttpResponse:
        try:
            return super().form_valid(form)
        except ValidationError as error:
            # The team filled up between validation and saving (checked again under a lock).
            form.add_error(None, error)
            return self.form_invalid(form)
