"""Keeps the search index in step with the database, after each committed transaction (ADR 0007).

django-elasticsearch-dsl's own processor indexes inside post_save: a stopped Elasticsearch
then breaks the save, and a rolled back transaction leaves its data in the index.
Here the index changes only once the transaction is committed, and an Elasticsearch
error is logged instead of raised. `search_index --rebuild` catches up afterwards.
"""

import copy
import logging
from collections.abc import Callable
from typing import Any

from django.db import models, transaction
from django_elasticsearch_dsl.apps import DEDConfig
from django_elasticsearch_dsl.registries import registry
from django_elasticsearch_dsl.signals import BaseSignalProcessor

from .services import ERREURS_ELASTICSEARCH

logger = logging.getLogger(__name__)


def _apres_validation(action: Callable[[], None], instance: models.Model) -> None:
    def executer() -> None:
        try:
            action()
        except ERREURS_ELASTICSEARCH:
            logger.exception(
                "Search index not updated for %s %s; run `search_index --rebuild` once Elasticsearch is back.",
                instance._meta.label,
                instance.pk,
            )

    transaction.on_commit(executer)


def _reindexer(document: type, ids: list[int]) -> None:
    document().update(document().get_queryset().filter(pk__in=ids))


def _suivi(instance: models.Model) -> bool:
    return DEDConfig.autosync_enabled() and instance.__class__ in registry


class OnCommitSignalProcessor(BaseSignalProcessor):
    def setup(self) -> None:
        models.signals.post_save.connect(self.handle_save)
        models.signals.pre_delete.connect(self.handle_pre_delete)
        models.signals.post_delete.connect(self.handle_delete)

    def teardown(self) -> None:
        models.signals.post_save.disconnect(self.handle_save)
        models.signals.pre_delete.disconnect(self.handle_pre_delete)
        models.signals.post_delete.disconnect(self.handle_delete)

    def handle_save(self, sender: type[models.Model], instance: models.Model, **kwargs: Any) -> None:
        if not _suivi(instance):
            return

        def indexer() -> None:
            registry.update(instance)
            registry.update_related(instance)

        _apres_validation(indexer, instance)

    def handle_pre_delete(self, sender: type[models.Model], instance: models.Model, **kwargs: Any) -> None:
        """Remembers the documents that mention the instance, such as the players of a deleted team.

        Their rows change without any signal (on_delete=SET_NULL is one UPDATE), and after the
        deletion nothing links them to the instance any more: they are reindexed after the commit.
        """
        if not _suivi(instance):
            return
        for document in registry.get_documents():
            if sender not in document.django.related_models:
                continue
            ids = list(document().get_instances_from_related(instance).values_list("pk", flat=True))
            if ids:
                _apres_validation(lambda doc=document, ids=ids: _reindexer(doc, ids), instance)

    def handle_delete(self, sender: type[models.Model], instance: models.Model, **kwargs: Any) -> None:
        if not _suivi(instance):
            return
        # Django sets the primary key to None once the deletion is over: keep a copy that still has it.
        supprime = copy.copy(instance)
        _apres_validation(lambda: registry.delete(supprime, raise_on_error=False), instance)
