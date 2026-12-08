from django.test import TestCase

from apps.tournoi.models import NOM_EQUIPE_DEJA_PRIS, Equipe, Joueur, Poste
from apps.tournoi.serializers import EquipeSerializer, JoueurSerializer


class EquipeSerializerTests(TestCase):
    def test_exposes_id_name_city_and_player_count(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=equipe)

        self.assertEqual(
            EquipeSerializer(equipe).data, {"id": equipe.pk, "nom": "Cavigal", "ville": "Nice", "nb_joueurs": 1}
        )

    def test_valid_data_creates_a_team(self):
        serializer = EquipeSerializer(data={"nom": "  Cavigal ", "ville": "Nice"})

        self.assertTrue(serializer.is_valid(), serializer.errors)
        self.assertEqual(serializer.save().nom, "Cavigal")

    def test_name_longer_than_50_characters_is_rejected(self):
        serializer = EquipeSerializer(data={"nom": "x" * 51, "ville": "Nice"})

        self.assertFalse(serializer.is_valid())
        self.assertIn("nom", serializer.errors)

    def test_model_rules_apply_through_the_api(self):
        Equipe.objects.create(nom="Cavigal", ville="Nice")
        serializer = EquipeSerializer(data={"nom": "CAVIGAL", "ville": "Nice"})

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors, {"nom": [NOM_EQUIPE_DEJA_PRIS]})

    def test_partial_update_keeps_the_other_fields(self):
        equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")
        serializer = EquipeSerializer(equipe, data={"ville": "Antibes"}, partial=True)

        self.assertTrue(serializer.is_valid(), serializer.errors)
        serializer.save()
        equipe.refresh_from_db()
        self.assertEqual((equipe.nom, equipe.ville), ("Cavigal", "Antibes"))


class JoueurSerializerTests(TestCase):
    def setUp(self):
        self.equipe = Equipe.objects.create(nom="Cavigal", ville="Nice")

    def test_exposes_the_position_label_and_the_team(self):
        joueur = Joueur.objects.create(nom="Hugo Lloris", poste=Poste.GARDIEN, equipe=self.equipe)

        self.assertEqual(
            JoueurSerializer(joueur).data,
            {
                "id": joueur.pk,
                "nom": "Hugo Lloris",
                "poste": "gardien",
                "poste_libelle": "Gardien",
                "equipe": self.equipe.pk,
                "equipe_nom": "Cavigal",
            },
        )

    def test_player_without_team(self):
        data = JoueurSerializer(Joueur.objects.create(nom="Libre", poste=Poste.MILIEU)).data

        self.assertEqual((data["equipe"], data["equipe_nom"]), (None, None))

    def test_unknown_position_is_rejected(self):
        serializer = JoueurSerializer(data={"nom": "X", "poste": "libero"})

        self.assertFalse(serializer.is_valid())
        self.assertIn("poste", serializer.errors)

    def test_the_team_limit_applies_through_the_api(self):
        Joueur.objects.bulk_create(Joueur(nom=f"J{n}", poste=Poste.MILIEU, equipe=self.equipe) for n in range(11))
        serializer = JoueurSerializer(data={"nom": "Douzième", "poste": "attaquant", "equipe": self.equipe.pk})

        self.assertFalse(serializer.is_valid())
        self.assertEqual(serializer.errors, {"equipe": ["Cavigal compte déjà 11 joueurs, le maximum pour une équipe."]})
