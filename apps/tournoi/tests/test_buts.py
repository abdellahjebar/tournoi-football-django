from django.core.exceptions import ValidationError
from django.db.models import ProtectedError
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APITestCase

from apps.tournoi.models import But, Equipe, Joueur, Match, Poste


class ButsFixture:
    """A played match, OGC Nice 2 - 1 AS Monaco, with one forward per team and a player without a team."""

    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        cls.cannes = Equipe.objects.create(nom="AS Cannes", ville="Cannes")
        cls.nicois = Joueur.objects.create(nom="Théo Marchetti", poste=Poste.ATTAQUANT, equipe=cls.nice)
        cls.monegasque = Joueur.objects.create(nom="Enzo Ravel", poste=Poste.ATTAQUANT, equipe=cls.monaco)
        cls.cannois = Joueur.objects.create(nom="Paul Ferri", poste=Poste.MILIEU, equipe=cls.cannes)
        cls.match = Match.objects.create(
            equipe_domicile=cls.nice, equipe_exterieur=cls.monaco, buts_domicile=2, buts_exterieur=1
        )

    def marquer(self, joueur, minute=10, match=None):
        but = But(match=match or self.match, joueur=joueur, minute=minute)
        but.full_clean()
        but.save()
        return but


class ButModelTests(ButsFixture, TestCase):
    def test_un_but_compte_pour_l_equipe_du_buteur(self):
        but = self.marquer(self.nicois)

        self.assertEqual(but.equipe, self.nice)
        self.assertEqual(str(but), "Théo Marchetti (10e)")

    def test_les_buteurs_sont_une_relation_plusieurs_a_plusieurs(self):
        self.marquer(self.nicois, 12)
        self.marquer(self.nicois, 80)
        self.marquer(self.monegasque, 45)

        self.assertEqual(set(self.match.buteurs.all()), {self.nicois, self.monegasque})
        self.assertEqual(list(self.nicois.matchs_marques.distinct()), [self.match])

    def test_le_but_reste_a_son_equipe_si_le_joueur_part(self):
        but = self.marquer(self.nicois)

        self.nicois.equipe = self.cannes
        self.nicois.save()

        but.refresh_from_db()
        self.assertEqual(but.equipe, self.nice)

    def test_corriger_la_minute_garde_l_equipe_du_but(self):
        but = self.marquer(self.nicois)
        self.nicois.equipe = self.cannes
        self.nicois.save()

        but = But.objects.get(pk=but.pk)
        but.minute = 11
        but.full_clean()
        but.save()

        self.assertEqual((but.minute, but.equipe), (11, self.nice))

    def test_match_a_jouer(self):
        a_jouer = Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.cannes)

        with self.assertRaisesMessage(ValidationError, "Saisissez d'abord le score de ce match."):
            self.marquer(self.nicois, match=a_jouer)

    def test_buteur_hors_du_match(self):
        with self.assertRaisesMessage(ValidationError, "Le buteur doit jouer dans l'une des deux équipes du match."):
            self.marquer(self.cannois)

    def test_buteur_sans_equipe(self):
        libre = Joueur.objects.create(nom="Marc Dalmasso", poste=Poste.MILIEU)

        with self.assertRaisesMessage(ValidationError, "Le buteur doit jouer dans l'une des deux équipes du match."):
            self.marquer(libre)

    def test_pas_plus_de_buteurs_que_de_buts(self):
        self.marquer(self.monegasque)

        with self.assertRaisesMessage(ValidationError, "Les 1 but de AS Monaco ont déjà leur buteur."):
            self.marquer(self.monegasque, 70)

    def test_pluriel_quand_plusieurs_buts(self):
        self.marquer(self.nicois, 1)
        self.marquer(self.nicois, 2)

        with self.assertRaisesMessage(ValidationError, "Les 2 buts de OGC Nice ont déjà leur buteur."):
            self.marquer(self.nicois, 3)

    def test_equipe_qui_n_a_pas_marque(self):
        match = Match.objects.create(
            equipe_domicile=self.cannes, equipe_exterieur=self.monaco, buts_domicile=0, buts_exterieur=3
        )

        with self.assertRaisesMessage(ValidationError, "AS Cannes n'a pas marqué dans ce match."):
            self.marquer(self.cannois, match=match)

    def test_la_limite_est_verifiee_aussi_a_l_enregistrement(self):
        self.marquer(self.monegasque)

        with self.assertRaises(ValidationError):
            But(match=self.match, joueur=self.monegasque, minute=88).save()

    def test_minute_entre_1_et_130(self):
        for minute in (0, 131):
            with self.subTest(minute=minute), self.assertRaises(ValidationError):
                But(match=self.match, joueur=self.nicois, minute=minute).full_clean()

    def test_clean_sans_match_ni_joueur_laisse_les_champs_signaler(self):
        with self.assertRaises(ValidationError) as erreur:
            But(minute=10).full_clean()

        self.assertEqual(set(erreur.exception.message_dict), {"match", "joueur"})

    def test_un_buteur_ne_peut_pas_etre_supprime(self):
        self.marquer(self.nicois)

        with self.assertRaises(ProtectedError):
            self.nicois.delete()

    def test_supprimer_le_match_supprime_ses_buts(self):
        self.marquer(self.nicois)

        self.match.delete()

        self.assertFalse(But.objects.exists())

    def test_classement_des_buteurs(self):
        self.marquer(self.nicois, 1)
        self.marquer(self.nicois, 2)
        self.marquer(self.monegasque, 3)

        self.assertEqual(
            [(j.nom, j.nb_buts) for j in Joueur.objects.buteurs()], [("Théo Marchetti", 2), ("Enzo Ravel", 1)]
        )


class MatchAvecButeursTests(ButsFixture, TestCase):
    """The score and the teams of a match stay consistent with its scorers."""

    def setUp(self):
        self.marquer(self.nicois, 10)
        self.marquer(self.nicois, 20)

    def verifier(self, **champs):
        match = Match.objects.get(pk=self.match.pk)
        for champ, valeur in champs.items():
            setattr(match, champ, valeur)
        match.full_clean()

    def test_le_score_ne_descend_pas_sous_les_buteurs(self):
        with self.assertRaisesMessage(ValidationError, "2 buteurs saisis : le score ne peut pas être inférieur."):
            self.verifier(buts_domicile=1)

    def test_singulier_pour_un_buteur(self):
        self.marquer(self.monegasque, 30)

        with self.assertRaisesMessage(ValidationError, "1 buteur saisi : le score ne peut pas être inférieur."):
            self.verifier(buts_exterieur=0)

    def test_effacer_le_score_demande_de_supprimer_les_buteurs(self):
        with self.assertRaisesMessage(ValidationError, "supprimez-les avant d'effacer le score"):
            self.verifier(buts_domicile=None, buts_exterieur=None)

    def test_les_equipes_ne_changent_plus(self):
        with self.assertRaisesMessage(ValidationError, "ses équipes ne peuvent plus changer"):
            self.verifier(equipe_domicile=self.cannes)

    def test_un_score_plus_eleve_reste_possible(self):
        self.verifier(buts_domicile=4)

    def test_un_match_sans_buteur_change_librement(self):
        autre = Match.objects.create(equipe_domicile=self.cannes, equipe_exterieur=self.monaco)
        autre.buts_domicile, autre.buts_exterieur = 1, 0
        autre.full_clean()


class ButApiTests(ButsFixture, APITestCase):
    liste = reverse("api:but-list")

    def test_ajouter_un_but(self):
        response = self.client.post(
            self.liste, {"match": self.match.pk, "joueur": self.nicois.pk, "minute": 33}, format="json"
        )

        self.assertEqual(response.status_code, 201)
        self.assertEqual(
            {k: response.data[k] for k in ("minute", "joueur_nom", "equipe", "equipe_nom")},
            {"minute": 33, "joueur_nom": "Théo Marchetti", "equipe": self.nice.pk, "equipe_nom": "OGC Nice"},
        )

    def test_but_refuse_au_format_commun(self):
        response = self.client.post(
            self.liste, {"match": self.match.pk, "joueur": self.cannois.pk, "minute": 33}, format="json"
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("joueur", response.data["error"]["details"])

    def test_filtrer_par_match_et_supprimer(self):
        but = self.marquer(self.nicois)

        response = self.client.get(self.liste, {"match": self.match.pk})
        self.assertEqual([b["id"] for b in response.data["results"]], [but.pk])

        self.assertEqual(self.client.delete(reverse("api:but-detail", args=[but.pk])).status_code, 204)

    def test_un_but_ne_se_modifie_pas(self):
        but = self.marquer(self.nicois)

        response = self.client.patch(reverse("api:but-detail", args=[but.pk]), {"minute": 50}, format="json")

        self.assertEqual(response.status_code, 405)

    def test_le_match_liste_ses_buteurs(self):
        self.marquer(self.monegasque, 40)
        self.marquer(self.nicois, 5)

        response = self.client.get(reverse("api:match-detail", args=[self.match.pk]))

        self.assertEqual(
            [(b["minute"], b["joueur_nom"]) for b in response.data["buts"]], [(5, "Théo Marchetti"), (40, "Enzo Ravel")]
        )

    def test_supprimer_un_buteur_repond_409(self):
        self.marquer(self.nicois)

        response = self.client.delete(reverse("api:joueur-detail", args=[self.nicois.pk]))

        self.assertEqual(response.status_code, 409)

    def test_classement_des_buteurs(self):
        self.marquer(self.nicois, 1)

        response = self.client.get(reverse("api:joueur-buteurs"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.data["results"],
            [
                {
                    "id": self.nicois.pk,
                    "nom": "Théo Marchetti",
                    "equipe": self.nice.pk,
                    "equipe_nom": "OGC Nice",
                    "nb_buts": 1,
                }
            ],
        )
