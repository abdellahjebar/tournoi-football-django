"""Search page (ADR 0007): Elasticsearch, or the database with a notice when it is unavailable."""

import logging
from dataclasses import dataclass
from typing import Any

from django.core.paginator import Page, Paginator
from django.views.generic import TemplateView

from apps.core.querystring import segmented_options
from apps.tournoi.models import Poste

from .serializers import LONGUEUR_MAX_RECHERCHE
from .services import (
    RechercheIndisponible,
    recherche_active,
    rechercher_equipes,
    rechercher_equipes_en_base,
    rechercher_joueurs,
    rechercher_joueurs_en_base,
)

logger = logging.getLogger(__name__)

TYPES = [("equipes", "Équipes"), ("joueurs", "Joueurs")]


@dataclass(frozen=True)
class Section:
    cle: str
    titre: str
    page: Page
    voir_tout_url: str  # « Tout »: link to the whole list when the preview shows only its start


class RechercheView(TemplateView):
    """« Tout » shows the start of both lists; « Équipes » or « Joueurs » pages through one of them.

    The results area is rendered alone when htmx asks for it (search as you type, filters, pages).
    """

    template_name = "recherche/recherche.html"
    resultats_template_name = "recherche/_resultats.html"
    apercu = 5
    page_size = 20

    def get_template_names(self) -> list[str]:
        htmx = self.request.htmx
        if htmx.target == "resultats" and not htmx.history_restore_request:
            return [self.resultats_template_name]
        return [self.template_name]

    def get_context_data(self, **kwargs: Any) -> dict[str, Any]:
        context = super().get_context_data(**kwargs)
        get = self.request.GET
        q = get.get("q", "").strip()[:LONGUEUR_MAX_RECHERCHE]
        type_ = get.get("type", "") if get.get("type") in dict(TYPES) else ""
        poste = get.get("poste", "") if type_ == "joueurs" and get.get("poste") in Poste.values else ""

        sections, simplifiee = [], False
        if q or poste:
            try:
                sections = self.sections(q, type_, poste, en_base=False)
            except RechercheIndisponible:
                if recherche_active():
                    logger.warning("Search page fell back to the database: Elasticsearch unavailable.", exc_info=True)
                sections, simplifiee = self.sections(q, type_, poste, en_base=True), True

        context.update(
            query=q,
            type=type_,
            poste=poste,
            sections=sections,
            nb_resultats=sum(section.page.paginator.count for section in sections),
            recherche_simplifiee=simplifiee,
            type_options=segmented_options(self.request, "type", TYPES, "Tout"),
            poste_options=segmented_options(self.request, "poste", Poste.choices, "Tous") if type_ == "joueurs" else [],
        )
        return context

    def sections(self, q: str, type_: str, poste: str, *, en_base: bool) -> list[Section]:
        equipes = rechercher_equipes_en_base if en_base else rechercher_equipes
        joueurs = rechercher_joueurs_en_base if en_base else rechercher_joueurs
        listes = []
        if type_ in ("", "equipes") and q:
            listes.append(("equipes", "Équipes", equipes(q)))
        if type_ in ("", "joueurs"):
            listes.append(("joueurs", "Joueurs", joueurs(q, poste)))

        taille = self.page_size if type_ else self.apercu
        numero = self.request.GET.get("page") if type_ else 1
        sections = []
        for cle, titre, resultats in listes:
            page = Paginator(resultats, taille).get_page(numero)
            voir_tout = ""
            if not type_ and page.has_next():
                query = self.request.GET.copy()
                query["type"] = cle
                voir_tout = f"?{query.urlencode()}"
            sections.append(Section(cle, titre, page, voir_tout))
        return sections
