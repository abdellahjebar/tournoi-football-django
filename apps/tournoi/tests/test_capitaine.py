from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from apps.tournoi.models import CAPITAINE_HORS_EQUIPE, Equipe, Joueur, Poste


class CapitaineModelTests(TestCase):
    """Equipe.capitaine: a one-to-one relation with a player of the team."""

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")

    def setUp(self):
        self.dante = Joueur.objects.create(nom="Lucas Bernardi", poste=Poste.DEFENSEUR, equipe=self.nice)

    def nommer(self, equipe, joueur):
        equipe.capitaine = joueur
        equipe.full_clean()
        equipe.save()

    def test_un_joueur_de_l_equipe_peut_etre_capitaine(self):
        self.nommer(self.nice, self.dante)

        self.assertEqual(Joueur.objects.get(pk=self.dante.pk).equipe_capitaine, self.nice)

    def test_le_capitaine_doit_jouer_dans_l_equipe(self):
        with self.assertRaisesMessage(ValidationError, CAPITAINE_HORS_EQUIPE):
            self.nommer(self.monaco, self.dante)

    def test_une_nouvelle_equipe_n_a_pas_encore_de_capitaine_possible(self):
        with self.assertRaisesMessage(ValidationError, CAPITAINE_HORS_EQUIPE):
            Equipe(nom="Cavigal", ville="Nice", capitaine=self.dante).full_clean()

    def test_un_joueur_capitaine_d_une_seule_equipe(self):
        self.nommer(self.nice, self.dante)

        with self.assertRaises(IntegrityError):
            Equipe.objects.filter(pk=self.monaco.pk).update(capitaine=self.dante)

    def test_changer_d_equipe_retire_le_brassard(self):
        self.nommer(self.nice, self.dante)

        self.dante.equipe = self.monaco
        self.dante.save()

        self.nice.refresh_from_db()
        self.assertIsNone(self.nice.capitaine)

    def test_quitter_toute_equipe_retire_le_brassard(self):
        self.nommer(self.nice, self.dante)

        self.dante.equipe = None
        self.dante.save()

        self.nice.refresh_from_db()
        self.assertIsNone(self.nice.capitaine)

    def test_modifier_le_capitaine_sans_changer_d_equipe_le_garde(self):
        self.nommer(self.nice, self.dante)

        self.dante.nom = "Lucas Bernardi-Rossi"
        self.dante.save()

        self.nice.refresh_from_db()
        self.assertEqual(self.nice.capitaine, self.dante)

    def test_supprimer_le_capitaine_vide_le_champ(self):
        self.nommer(self.nice, self.dante)

        self.dante.delete()

        self.nice.refresh_from_db()
        self.assertIsNone(self.nice.capitaine)


class CapitaineApiTests(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        cls.joueur = Joueur.objects.create(nom="Lucas Bernardi", poste=Poste.DEFENSEUR, equipe=cls.nice)

    def url(self, equipe):
        return reverse("api:equipe-detail", args=[equipe.pk])

    def test_nommer_un_capitaine(self):
        response = self.client.patch(self.url(self.nice), {"capitaine": self.joueur.pk}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            (response.data["capitaine"], response.data["capitaine_nom"]), (self.joueur.pk, "Lucas Bernardi")
        )

    def test_capitaine_d_une_autre_equipe_refuse(self):
        response = self.client.patch(self.url(self.monaco), {"capitaine": self.joueur.pk}, format="json")

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.data["error"]["details"]["capitaine"], [CAPITAINE_HORS_EQUIPE])

    def test_retirer_le_capitaine(self):
        self.nice.capitaine = self.joueur
        self.nice.save()

        response = self.client.patch(self.url(self.nice), {"capitaine": None}, format="json")

        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["capitaine"])
