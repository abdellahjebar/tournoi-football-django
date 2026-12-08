from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import IntegrityError, models, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from apps.tournoi.models import MATCH_CONTRE_SOI, MATCH_DEJA_PROGRAMME, SCORE_INCOMPLET, Equipe, Match


class MatchModelTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="Cavigal", ville="Nice")
        cls.antibes = Equipe.objects.create(nom="FC Antibes", ville="Antibes")

    def test_links_two_teams_and_their_goals(self):
        match = Match.objects.create(
            equipe_domicile=self.nice, equipe_exterieur=self.antibes, buts_domicile=2, buts_exterieur=1
        )

        self.assertEqual(match.equipe_domicile, self.nice)
        self.assertEqual(match.equipe_exterieur, self.antibes)
        self.assertEqual(list(self.nice.matchs_domicile.all()), [match])
        self.assertEqual(list(self.antibes.matchs_exterieur.all()), [match])
        self.assertTrue(match.joue)
        self.assertEqual(str(match), "Cavigal 2 - 1 FC Antibes")

    def test_a_match_without_score_is_still_to_play(self):
        match = Match(equipe_domicile=self.nice, equipe_exterieur=self.antibes)
        match.full_clean()
        match.save()

        self.assertFalse(match.joue)
        self.assertEqual(str(match), "Cavigal - FC Antibes (à jouer)")
        self.assertEqual(list(Match.objects.a_jouer()), [match])
        self.assertEqual(list(Match.objects.joues()), [])

    def test_teams_are_required_and_the_date_optional(self):
        with self.assertRaises(ValidationError) as ctx:
            Match().full_clean()

        self.assertEqual(set(ctx.exception.message_dict), {"equipe_domicile", "equipe_exterieur"})

    def test_a_team_cannot_play_itself(self):
        with self.assertRaises(ValidationError) as ctx:
            Match(equipe_domicile=self.nice, equipe_exterieur=self.nice).full_clean()

        self.assertEqual(ctx.exception.message_dict, {"equipe_exterieur": [MATCH_CONTRE_SOI]})

    def test_goals_cannot_be_negative(self):
        match = Match(equipe_domicile=self.nice, equipe_exterieur=self.antibes, buts_domicile=-1, buts_exterieur=0)

        with self.assertRaises(ValidationError) as ctx:
            match.full_clean()

        self.assertIn("buts_domicile", ctx.exception.message_dict)

    def test_both_scores_or_none(self):
        match = Match(equipe_domicile=self.nice, equipe_exterieur=self.antibes, buts_domicile=1)

        with self.assertRaises(ValidationError) as ctx:
            match.full_clean()

        self.assertEqual(ctx.exception.message_dict, {NON_FIELD_ERRORS: [SCORE_INCOMPLET]})

    def test_each_pair_meets_once_whichever_team_is_at_home(self):
        Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.antibes)

        for domicile, exterieur in ((self.nice, self.antibes), (self.antibes, self.nice)):
            with self.subTest(domicile=domicile.nom), self.assertRaises(ValidationError) as ctx:
                Match(equipe_domicile=domicile, equipe_exterieur=exterieur).full_clean()
            self.assertEqual(ctx.exception.message_dict, {"equipe_exterieur": [MATCH_DEJA_PROGRAMME]})

    def test_a_match_can_be_edited_to_enter_its_score(self):
        match = Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.antibes)
        match.buts_domicile, match.buts_exterieur = 0, 0

        match.full_clean()
        match.save()

    def test_a_pair_created_meanwhile_is_reported_on_the_field(self):
        Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.antibes)

        # save() without full_clean(), as when two requests pass validation at the same time.
        with self.assertRaises(ValidationError) as ctx:
            Match(equipe_domicile=self.antibes, equipe_exterieur=self.nice).save()

        self.assertEqual(ctx.exception.message_dict, {"equipe_exterieur": [MATCH_DEJA_PROGRAMME]})
        self.assertEqual(Match.objects.count(), 1)

    def test_other_database_errors_are_not_hidden(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Match(equipe_domicile=self.nice, equipe_exterieur=self.nice).save()

    def test_database_refuses_what_validation_would_refuse(self):
        constraints = {c.name for c in Match._meta.constraints}

        attendues = {"match_equipes_differentes", "match_score_complet_ou_vide", "match_paire_unique"}
        self.assertEqual(constraints, attendues)
        self.assertIsInstance(Match._meta.get_field("buts_domicile"), models.PositiveSmallIntegerField)

    def test_a_team_with_matches_cannot_be_deleted(self):
        Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.antibes)

        with self.assertRaises(ProtectedError):
            self.nice.delete()

    def test_matches_are_sorted_by_date_then_creation(self):
        monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        sans_date = Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.antibes)
        tard = Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=monaco, date="2027-03-02")
        tot = Match.objects.create(equipe_domicile=monaco, equipe_exterieur=self.antibes, date="2027-03-01")

        self.assertEqual(list(Match.objects.all()), [tot, tard, sans_date])
