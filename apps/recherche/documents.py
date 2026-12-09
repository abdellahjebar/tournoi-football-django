"""What the search index holds (ADR 0007).

The database stays the source of truth: these indices are copies made for searching,
kept in step by signals.py and rebuilt from the database by `search_index --rebuild`.
"""

from django.conf import settings
from django.db.models import QuerySet
from django_elasticsearch_dsl import Document, fields
from django_elasticsearch_dsl.registries import registry
from elasticsearch.dsl import analyzer, normalizer, token_filter

from apps.tournoi.models import Equipe, Joueur

# Case and accents do not matter: « etienne » finds « Saint-Étienne ».
SANS_ACCENTS = analyzer("sans_accents", tokenizer="standard", filter=["lowercase", "asciifolding"])
TRI = normalizer("tri", filter=["lowercase", "asciifolding"])
# Every start of every word (« k », « ky », « kyl »...), with the offsets of the whole word:
# used only to highlight the words of a name that the query matched.
PREFIXES = analyzer(
    "prefixes",
    tokenizer="standard",
    filter=["lowercase", "asciifolding", token_filter("debuts_de_mots", "edge_ngram", min_gram=1, max_gram=20)],
)

# One small node: one shard, no replica (a replica could never be placed, the index would stay yellow).
REGLAGES_INDEX = {"number_of_shards": 1, "number_of_replicas": 0}


def nom_index(nom: str) -> str:
    return f"{settings.ELASTICSEARCH_INDEX_PREFIX}-{nom}"


@registry.register_document
class EquipeDocument(Document):
    nom = fields.SearchAsYouTypeField(analyzer=SANS_ACCENTS)
    nom_tri = fields.KeywordField(attr="nom", normalizer=TRI)
    nom_prefixes = fields.TextField(attr="nom", analyzer=PREFIXES, search_analyzer=SANS_ACCENTS)
    ville = fields.TextField(analyzer=SANS_ACCENTS)

    class Index:
        name = nom_index("equipes")
        settings = REGLAGES_INDEX

    class Django:
        model = Equipe


@registry.register_document
class JoueurDocument(Document):
    nom = fields.SearchAsYouTypeField(analyzer=SANS_ACCENTS)
    nom_tri = fields.KeywordField(attr="nom", normalizer=TRI)
    nom_prefixes = fields.TextField(attr="nom", analyzer=PREFIXES, search_analyzer=SANS_ACCENTS)
    poste = fields.KeywordField()
    poste_libelle = fields.TextField(attr="get_poste_display", analyzer=SANS_ACCENTS)
    equipe = fields.ObjectField(
        properties={"id": fields.IntegerField(), "nom": fields.TextField(analyzer=SANS_ACCENTS)},
    )

    class Index:
        name = nom_index("joueurs")
        settings = REGLAGES_INDEX

    class Django:
        model = Joueur
        # A player's document holds the name of their team: renaming the team reindexes them.
        related_models = (Equipe,)

    def get_queryset(self) -> QuerySet[Joueur]:
        return super().get_queryset().select_related("equipe")

    def get_instances_from_related(self, related_instance: Equipe) -> QuerySet[Joueur]:
        return related_instance.joueurs.select_related("equipe")
