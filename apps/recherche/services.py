"""Searches teams and players in Elasticsearch (ADR 0007).

The results are lazy and sliceable, so Django's and DRF's paginators fetch one page at a time.
"""

from dataclasses import dataclass
from typing import Any

from django.conf import settings
from django.utils.html import escape
from django.utils.safestring import SafeString, mark_safe
from elastic_transport import TransportError
from elasticsearch import ApiError
from elasticsearch.dsl import Q, Search
from elasticsearch.dsl.connections import connections
from elasticsearch.helpers import BulkIndexError

from .documents import EquipeDocument, JoueurDocument

ERREURS_ELASTICSEARCH = (ApiError, TransportError, BulkIndexError)

# Highlight marks from the Unicode private use area: they never occur in a name, and escape()
# leaves them alone, so the text is escaped first and the marks become <mark> afterwards.
DEBUT_MARQUE, FIN_MARQUE = "", ""
TRI = ("_score", "nom_tri")
CHAMPS_NOM = ["nom", "nom._2gram", "nom._3gram"]
CHAMP_SURLIGNE = "nom_prefixes"
# One typo allowed from 4 letters, two from 7: shorter words are often the start of another one.
FAUTES = "AUTO:4,7"


class RechercheIndisponible(Exception):
    """Elasticsearch is not configured or does not answer."""


def recherche_active() -> bool:
    return bool(settings.ELASTICSEARCH_URL)


def etat_recherche() -> str:
    """For /health/: « ok », « unreachable » or « disabled ». Never waits more than a second."""
    if not recherche_active():
        return "disabled"
    try:
        disponible = connections.get_connection().options(request_timeout=1).ping()
    except ERREURS_ELASTICSEARCH:
        disponible = False
    return "ok" if disponible else "unreachable"


def surligner(fragment: str | None, texte: str) -> SafeString:
    """Escaped text in which the highlighted parts are wrapped in <mark>."""
    html = escape(fragment or texte).replace(DEBUT_MARQUE, "<mark>").replace(FIN_MARQUE, "</mark>")
    return mark_safe(html)  # noqa: S308 - escaped on the line above; only our own marks are added.


@dataclass(frozen=True)
class EquipeTrouvee:
    id: int
    nom: str
    ville: str
    nom_surligne: SafeString


@dataclass(frozen=True)
class EquipeDuJoueur:
    id: int
    nom: str


@dataclass(frozen=True)
class JoueurTrouve:
    id: int
    nom: str
    poste: str
    poste_libelle: str
    equipe: EquipeDuJoueur | None
    nom_surligne: SafeString


def _nom_surligne(hit: Any) -> SafeString:
    fragments = hit.meta.to_dict().get("highlight", {}).get(CHAMP_SURLIGNE)
    return surligner(fragments[0] if fragments else None, hit.nom)


def _equipe(hit: Any) -> EquipeTrouvee:
    return EquipeTrouvee(id=int(hit.meta.id), nom=hit.nom, ville=hit.ville, nom_surligne=_nom_surligne(hit))


def _joueur(hit: Any) -> JoueurTrouve:
    equipe = hit.to_dict().get("equipe") or {}
    return JoueurTrouve(
        id=int(hit.meta.id),
        nom=hit.nom,
        poste=hit.poste,
        poste_libelle=hit.poste_libelle,
        equipe=EquipeDuJoueur(id=equipe["id"], nom=equipe["nom"]) if equipe.get("id") else None,
        nom_surligne=_nom_surligne(hit),
    )


class Resultats:
    """Search results read page by page, through count() and slicing, like a QuerySet."""

    def __init__(self, recherche: Search, convertir: Any) -> None:
        self._recherche = recherche
        self._convertir = convertir

    def count(self) -> int:
        try:
            return self._recherche.count()
        except ERREURS_ELASTICSEARCH as exc:
            raise RechercheIndisponible from exc

    def __len__(self) -> int:
        return self.count()

    def __getitem__(self, tranche: slice) -> list[Any]:
        try:
            reponse = self._recherche[tranche].execute()
        except ERREURS_ELASTICSEARCH as exc:
            raise RechercheIndisponible from exc
        return [self._convertir(hit) for hit in reponse]


def _correspondance(q: str, champs: list[str]) -> Q:
    """Every word must match; the last one may be the start of a word, the others may hold a typo."""
    return Q("multi_match", query=q, type="bool_prefix", fields=champs, operator="and", fuzziness=FAUTES)


def _preparer(recherche: Search, q: str) -> Search:
    if not recherche_active():
        raise RechercheIndisponible
    recherche = recherche.sort(*TRI)
    if not q:
        return recherche
    # Highlight whole words of the name that start with a word of the query (typo allowed).
    return recherche.highlight_options(
        number_of_fragments=0,
        pre_tags=[DEBUT_MARQUE],
        post_tags=[FIN_MARQUE],
        highlight_query=Q("match", nom_prefixes={"query": q, "fuzziness": FAUTES}).to_dict(),
    ).highlight(CHAMP_SURLIGNE)


def rechercher_equipes(q: str) -> Resultats:
    recherche = EquipeDocument.search().query(_correspondance(q, [*CHAMPS_NOM, "ville"]))
    return Resultats(_preparer(recherche, q), _equipe)


def rechercher_joueurs(q: str = "", poste: str = "") -> Resultats:
    """By name, position or team name; `poste` keeps only one position."""
    recherche = JoueurDocument.search()
    if q:
        recherche = recherche.query(_correspondance(q, [*CHAMPS_NOM, "poste_libelle", "equipe.nom"]))
    if poste:
        recherche = recherche.filter("term", poste=poste)
    return Resultats(_preparer(recherche, q), _joueur)
