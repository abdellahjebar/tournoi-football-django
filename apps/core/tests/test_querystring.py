from django.test import RequestFactory, SimpleTestCase

from apps.core.querystring import segmented_options

CHOICES = [("gardien", "Gardien"), ("milieu", "Milieu")]


class SegmentedOptionsTests(SimpleTestCase):
    def options(self, **params):
        return segmented_options(RequestFactory().get("/joueurs/", params), "poste", CHOICES, "Tous")

    def test_all_then_each_choice(self):
        self.assertEqual([o["label"] for o in self.options()], ["Tous", "Gardien", "Milieu"])

    def test_without_filter_all_is_active_and_points_to_the_page(self):
        options = self.options()

        self.assertEqual((options[0]["url"], options[0]["active"]), ("/joueurs/", True))
        self.assertEqual(options[1]["url"], "?poste=gardien")

    def test_keeps_the_search_and_goes_back_to_the_first_page(self):
        options = self.options(q="hugo", poste="milieu", page="3")

        self.assertEqual(options[0]["url"], "?q=hugo")
        self.assertEqual(options[1]["url"], "?q=hugo&poste=gardien")
        self.assertEqual([o["active"] for o in options], [False, False, True])
