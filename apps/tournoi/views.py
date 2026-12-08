from django.contrib.messages.views import SuccessMessageMixin
from django.db.models import QuerySet
from django.urls import reverse_lazy
from django.views.generic import CreateView

from apps.core.mixins import SearchPaginateMixin

from .forms import EquipeForm
from .models import Equipe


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
