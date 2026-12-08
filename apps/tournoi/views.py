from typing import Any

from django.contrib.messages.views import SuccessMessageMixin
from django.core.paginator import Paginator
from django.urls import reverse_lazy
from django.views.generic import CreateView

from .forms import EquipeForm
from .models import Equipe


class EquipeListCreateView(SuccessMessageMixin, CreateView):
    """Teams page: the list (search by name, pagination) and the creation form.

    A valid form redirects to the list (POST, redirect, GET), so reloading the page
    never creates the team twice. An invalid form is shown again with its errors.
    """

    model = Equipe
    form_class = EquipeForm
    template_name = "tournoi/equipes.html"
    success_url = reverse_lazy("tournoi:equipes")
    success_message = "Équipe « %(nom)s » créée."
    page_size = 20

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        query = self.request.GET.get("q", "").strip()
        equipes = Equipe.objects.all()
        if query:
            equipes = equipes.filter(nom__icontains=query)
        context["query"] = query
        context["page_obj"] = Paginator(equipes, self.page_size).get_page(self.request.GET.get("page"))
        return context
