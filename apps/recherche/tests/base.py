from unittest import skipUnless

from django.conf import settings
from django.test import TestCase, override_settings
from django_elasticsearch_dsl.registries import registry


@skipUnless(settings.ELASTICSEARCH_URL, "Elasticsearch non configuré (ELASTICSEARCH_URL)")
@override_settings(ELASTICSEARCH_DSL_AUTOSYNC=True)
class IndexTestCase(TestCase):
    """Runs against a real Elasticsearch, in the test indices (ELASTICSEARCH_INDEX_PREFIX)."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        for index in registry.get_indices():
            if index.exists():
                index.delete()
            index.create()

    @classmethod
    def tearDownClass(cls):
        for index in registry.get_indices():
            index.delete()
        super().tearDownClass()

    def setUp(self):
        for index in registry.get_indices():
            index._get_connection().delete_by_query(
                index=index._name, query={"match_all": {}}, refresh=True, conflicts="proceed"
            )

    def indexer_tout(self):
        """What `search_index --populate` does: the index then holds the whole database."""
        for document in registry.get_documents():
            document().update(document().get_queryset())
