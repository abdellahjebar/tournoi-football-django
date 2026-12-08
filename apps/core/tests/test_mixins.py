from django.test import SimpleTestCase

from apps.core.mixins import SearchPaginateMixin


class SearchPaginateMixinTests(SimpleTestCase):
    def test_subclasses_must_give_their_list(self):
        with self.assertRaises(NotImplementedError):
            SearchPaginateMixin().get_list_queryset()
