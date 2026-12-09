from django.test import TestCase
from django.urls import reverse

from apps.tournoi.models import CAPITAINE_HORS_EQUIPE, NOM_EQUIPE_DEJA_PRIS, Equipe, Joueur, Match, Poste

TIRET = "\N{EN DASH}"


class EquipePageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        cls.cannes = Equipe.objects.create(nom="AS Cannes", ville="Cannes")
        cls.gardien = Joueur.objects.create(nom="Hugo Morel", poste=Poste.GARDIEN, equipe=cls.nice)
        cls.avant = Joueur.objects.create(nom="Théo Marchetti", poste=Poste.ATTAQUANT, equipe=cls.nice)
        Match.objects.create(equipe_domicile=cls.nice, equipe_exterieur=cls.monaco, buts_domicile=2, buts_exterieur=1)
        Match.objects.create(equipe_domicile=cls.cannes, equipe_exterieur=cls.nice, buts_domicile=1, buts_exterieur=1)

    def url(self, equipe=None):
        return reverse("tournoi:equipe", args=[(equipe or self.nice).pk])

    def test_bilan_effectif_et_matchs(self):
        response = self.client.get(self.url())

        self.assertContains(response, '<h1 class="page-header__title">OGC Nice</h1>', html=False)
        bilan = response.context["bilan"]
        self.assertEqual(bilan["resultats"], f"1 {TIRET} 1 {TIRET} 0")
        self.assertEqual(bilan["joues"], "2 matchs joués")
        self.assertEqual((bilan["buts"], bilan["difference"]), (f"3 {TIRET} 2", "différence +1"))
        self.assertEqual(response.context["stats"].points, 4)
        self.assertContains(response, "Hugo Morel")
        vus = response.context["matchs"]
        self.assertEqual(
            [(v["adversaire"].nom, v["lieu"], v["resultat"][1]) for v in vus],
            [("AS Monaco", "Domicile", "V"), ("AS Cannes", "Extérieur", "N")],
        )
        self.assertContains(response, reverse("tournoi:equipe", args=[self.monaco.pk]))

    def test_equipe_sans_match_ni_joueur(self):
        equipe = Equipe.objects.create(nom="Grasse FC", ville="Grasse")

        response = self.client.get(self.url(equipe))

        self.assertContains(response, "aucun match joué")
        self.assertContains(response, "Aucun joueur dans cette équipe.")
        self.assertContains(response, "Aucun match pour cette équipe.")
        self.assertEqual(response.context["bilan"]["joues"], "0 match joué")

    def test_match_a_jouer_et_defaite(self):
        a_jouer = Match.objects.create(equipe_domicile=self.monaco, equipe_exterieur=self.cannes)
        Match.objects.filter(pk=a_jouer.pk).update(buts_domicile=0, buts_exterieur=3)
        Match.objects.create(
            equipe_domicile=Equipe.objects.create(nom="Grasse FC", ville="Grasse"), equipe_exterieur=self.monaco
        )

        vus = self.client.get(self.url(self.monaco)).context["matchs"]

        self.assertEqual([v["resultat"] and v["resultat"][1] for v in vus], ["D", "D", None])

    def test_inconnue(self):
        self.assertEqual(self.client.get(reverse("tournoi:equipe", args=[999999])).status_code, 404)

    def test_modifier_nom_et_ville(self):
        response = self.client.post(self.url(), {"nom": "OGC Nice Côte d'Azur", "ville": "Nice"}, follow=True)

        self.assertRedirects(response, self.url())
        self.assertContains(response, "Équipe « OGC Nice Côte d&#x27;Azur » modifiée.")

    def test_modification_refusee_garde_l_en_tete(self):
        response = self.client.post(self.url(), {"nom": "as monaco", "ville": "Nice"})

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, NOM_EQUIPE_DEJA_PRIS)
        self.assertEqual(response.context["stats"].nom, "OGC Nice")

    def test_le_capitaine_est_choisi_parmi_l_effectif(self):
        response = self.client.get(self.url())

        choix = list(response.context["capitaine_form"].fields["capitaine"].queryset)
        self.assertEqual(choix, [self.gardien, self.avant])


class CapitaineDepuisLaPageTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        cls.joueur = Joueur.objects.create(nom="Hugo Morel", poste=Poste.GARDIEN, equipe=cls.nice)
        cls.autre = Joueur.objects.create(nom="Enzo Ravel", poste=Poste.ATTAQUANT, equipe=cls.monaco)

    def poster(self, capitaine):
        return self.client.post(reverse("tournoi:equipe-capitaine", args=[self.nice.pk]), {"capitaine": capitaine})

    def test_nommer_puis_retirer(self):
        page = self.client.post(
            reverse("tournoi:equipe-capitaine", args=[self.nice.pk]), {"capitaine": self.joueur.pk}, follow=True
        )

        self.assertRedirects(page, reverse("tournoi:equipe", args=[self.nice.pk]))
        self.nice.refresh_from_db()
        self.assertEqual(self.nice.capitaine, self.joueur)
        self.assertContains(page, "Hugo Morel est capitaine de OGC Nice.")
        self.assertContains(page, 'class="chip chip--accent">Capitaine</span>')

        self.poster("")
        self.nice.refresh_from_db()
        self.assertIsNone(self.nice.capitaine)

    def test_retrait_annonce(self):
        response = self.poster("")

        self.assertContains(self.client.get(response.url), "OGC Nice n&#x27;a plus de capitaine.")

    def test_joueur_d_une_autre_equipe_refuse(self):
        response = self.poster(self.autre.pk)

        page = self.client.get(response.url)
        self.assertIn("Sélectionnez un choix valide", page.content.decode())
        self.nice.refresh_from_db()
        self.assertIsNone(self.nice.capitaine)
        self.assertNotIn(CAPITAINE_HORS_EQUIPE, page.content.decode())

    def test_get_refuse(self):
        self.assertEqual(self.client.get(reverse("tournoi:equipe-capitaine", args=[self.nice.pk])).status_code, 405)


class SuppressionEquipeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        cls.monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        cls.joueur = Joueur.objects.create(nom="Hugo Morel", poste=Poste.GARDIEN, equipe=cls.nice)

    def url(self, equipe):
        return reverse("tournoi:equipe-supprimer", args=[equipe.pk])

    def test_dialogue_de_confirmation_sur_la_page(self):
        response = self.client.get(reverse("tournoi:equipe", args=[self.nice.pk]))

        self.assertContains(response, 'data-bs-target="#supprimer-equipe"')
        self.assertContains(response, f'action="{self.url(self.nice)}"')

    def test_page_de_confirmation_sans_javascript(self):
        response = self.client.get(self.url(self.nice))

        self.assertContains(response, "Supprimer OGC Nice ?")

    def test_supprimer_libere_les_joueurs(self):
        response = self.client.post(self.url(self.nice), follow=True)

        self.assertRedirects(response, reverse("tournoi:equipes"))
        self.assertContains(response, "Équipe « OGC Nice » supprimée.")
        self.joueur.refresh_from_db()
        self.assertIsNone(self.joueur.equipe)

    def test_une_equipe_avec_des_matchs_reste(self):
        Match.objects.create(equipe_domicile=self.nice, equipe_exterieur=self.monaco)

        page = self.client.get(reverse("tournoi:equipe", args=[self.nice.pk]))
        self.assertFalse(page.context["suppression"]["possible"])
        self.assertContains(page, "OGC Nice a 1 match : une équipe qui a des matchs ne peut pas être supprimée.")
        self.assertNotContains(page, f'action="{self.url(self.nice)}"')

        response = self.client.post(self.url(self.nice), follow=True)
        self.assertRedirects(response, reverse("tournoi:equipe", args=[self.nice.pk]))
        self.assertContains(response, "Suppression impossible : 1 match en dépend.")
        self.assertTrue(Equipe.objects.filter(pk=self.nice.pk).exists())

    def test_textes_du_dialogue(self):
        Joueur.objects.create(nom="Enzo Ravel", poste=Poste.ATTAQUANT, equipe=self.monaco)
        Joueur.objects.create(nom="Paul Ferri", poste=Poste.MILIEU, equipe=self.monaco)
        grasse = Equipe.objects.create(nom="Grasse FC", ville="Grasse")
        cas = [
            (grasse, "Cette action est définitive."),
            (self.nice, "Son joueur restera inscrit, sans équipe. Cette action est définitive."),
            (self.monaco, "Ses 2 joueurs resteront inscrits, sans équipe. Cette action est définitive."),
        ]
        for equipe, texte in cas:
            with self.subTest(equipe=equipe.nom):
                page = self.client.get(reverse("tournoi:equipe", args=[equipe.pk]))
                self.assertEqual(page.context["suppression"]["texte"], texte)


class LiensVersLaPageEquipeTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.nice = Equipe.objects.create(nom="OGC Nice", ville="Nice")
        monaco = Equipe.objects.create(nom="AS Monaco", ville="Monaco")
        Match.objects.create(equipe_domicile=cls.nice, equipe_exterieur=monaco, buts_domicile=1, buts_exterieur=0)

    def test_liste_classement_et_accueil(self):
        lien = reverse("tournoi:equipe", args=[self.nice.pk])
        for page in ("tournoi:equipes", "tournoi:classement", "tournoi:accueil"):
            with self.subTest(page=page):
                self.assertContains(self.client.get(reverse(page)), f'href="{lien}"')
        # In a list updated by htmx, the link opens the whole page.
        self.assertContains(self.client.get(reverse("tournoi:equipes")), f'href="{lien}" hx-boost="false"')
