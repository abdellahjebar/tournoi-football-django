"""Fills the database with a demonstration tournament: teams, players, matches, scores and scorers.

Every name is invented. The draw is seeded, so two runs give the same tournament.
"""

import random
from datetime import date, timedelta
from typing import Any

from django.core.management.base import BaseCommand, CommandError, CommandParser
from django.db import transaction

from apps.tournoi.models import But, Equipe, Joueur, Match, Poste

EQUIPES = (
    ("Nice Riviera FC", "Nice"),
    ("Cannes Croisette", "Cannes"),
    ("Antibes Remparts", "Antibes"),
    ("Grasse Parfumeurs", "Grasse"),
    ("Menton Citrons", "Menton"),
    ("Vence Baous", "Vence"),
)
PRENOMS = (
    "Adrien",
    "Bastien",
    "Cédric",
    "Damien",
    "Elias",
    "Fabien",
    "Gaël",
    "Hugo",
    "Ilyes",
    "Jordan",
    "Kévin",
    "Lucas",
    "Mathis",
    "Nolan",
    "Oscar",
    "Paul",
    "Quentin",
    "Rayan",
    "Samuel",
    "Théo",
    "Valentin",
    "Yanis",
)
NOMS = (
    "Arnaud",
    "Baldacci",
    "Castel",
    "Delmas",
    "Estève",
    "Ferrand",
    "Giraud",
    "Hérault",
    "Isnard",
    "Jourdan",
    "Lambert",
    "Martel",
    "Navarro",
    "Orsini",
    "Pellegrin",
    "Rinaldi",
    "Sauvan",
    "Tosello",
    "Vidal",
    "Roux",
)
# Positions of a full squad; some teams leave the last places empty, so the squad sizes differ.
EFFECTIF = (Poste.GARDIEN, *[Poste.DEFENSEUR] * 4, *[Poste.MILIEU] * 3, *[Poste.ATTAQUANT] * 2, Poste.MILIEU)
TAILLES = (11, 10, 11, 9, 10, 11)
SANS_EQUIPE = 3
# Chance of scoring, by position.
POIDS_BUTEUR = {Poste.GARDIEN: 0, Poste.DEFENSEUR: 1, Poste.MILIEU: 3, Poste.ATTAQUANT: 6}
PREMIERE_JOURNEE = date(2027, 3, 6)
JOURNEES_JOUEES = 3
GRAINE = 2027


class Command(BaseCommand):
    help = "Remplit la base avec un tournoi de démonstration (noms inventés)."

    def add_arguments(self, parser: CommandParser) -> None:
        parser.add_argument(
            "--reset", action="store_true", help="Efface d'abord les équipes, joueurs, matchs et buts existants."
        )
        parser.add_argument(
            "--if-empty",
            action="store_true",
            help="Ne fait rien si la base contient déjà des données (pour un premier démarrage automatique).",
        )

    def handle(self, *args: Any, reset: bool = False, if_empty: bool = False, **options: Any) -> None:
        if reset and if_empty:
            raise CommandError("--reset et --if-empty s'excluent.")
        existe = Equipe.objects.exists() or Joueur.objects.exists()
        if existe and if_empty:
            self.stdout.write("La base contient déjà des données : tournoi de démonstration non chargé.")
            return
        if existe and not reset:
            raise CommandError("La base contient déjà des données : relancez avec --reset pour les remplacer.")
        hasard = random.Random(GRAINE)  # noqa: S311 (a reproducible draw, not a secret)
        with transaction.atomic():
            if reset:
                # Goals first: players and teams are protected while goals point to them.
                But.objects.all().delete()
                Match.objects.all().delete()
                Joueur.objects.all().delete()
                Equipe.objects.all().delete()
            equipes = self.creer_equipes(hasard)
            matchs = self.creer_matchs(equipes, hasard)
        joues = sum(1 for match in matchs if match.joue)
        self.stdout.write(
            self.style.SUCCESS(
                f"Tournoi de démonstration prêt : {len(equipes)} équipes, {Joueur.objects.count()} joueurs, "
                f"{len(matchs)} matchs dont {joues} joués, {But.objects.count()} buts."
            )
        )

    def creer_equipes(self, hasard: random.Random) -> list[Equipe]:
        noms = iter(hasard.sample([f"{prenom} {nom}" for prenom in PRENOMS for nom in NOMS], k=80))
        equipes = []
        for (nom, ville), taille in zip(EQUIPES, TAILLES, strict=True):
            equipe = Equipe.objects.create(nom=nom, ville=ville)
            joueurs = [Joueur.objects.create(nom=next(noms), poste=poste, equipe=equipe) for poste in EFFECTIF[:taille]]
            equipe.capitaine = hasard.choice([j for j in joueurs if j.poste != Poste.GARDIEN])
            equipe.save(update_fields=["capitaine"])
            equipes.append(equipe)
        for poste in (Poste.MILIEU, Poste.ATTAQUANT, Poste.DEFENSEUR)[:SANS_EQUIPE]:
            Joueur.objects.create(nom=next(noms), poste=poste)
        return equipes

    def creer_matchs(self, equipes: list[Equipe], hasard: random.Random) -> list[Match]:
        """Round robin (circle method): one match day a week, the first ones played."""
        matchs = []
        tour = list(equipes)
        for journee in range(len(equipes) - 1):
            jour = PREMIERE_JOURNEE + timedelta(weeks=journee)
            for i in range(len(tour) // 2):
                a, b = tour[i], tour[-1 - i]
                domicile, exterieur = (a, b) if (journee + i) % 2 == 0 else (b, a)
                match = Match(equipe_domicile=domicile, equipe_exterieur=exterieur, date=jour)
                if journee < JOURNEES_JOUEES:
                    match.buts_domicile, match.buts_exterieur = hasard.choices(range(5), (3, 4, 3, 2, 1), k=2)
                match.save()
                if match.joue:
                    self.marquer(match, hasard)
                matchs.append(match)
            tour.insert(1, tour.pop())
        return matchs

    def marquer(self, match: Match, hasard: random.Random) -> None:
        """Gives every goal a scorer of the right team, weighted by position, at distinct minutes."""
        minutes = iter(sorted(hasard.sample(range(1, 91), k=match.buts_domicile + match.buts_exterieur)))
        buteurs = []
        for equipe, score in (
            (match.equipe_domicile, match.buts_domicile),
            (match.equipe_exterieur, match.buts_exterieur),
        ):
            joueurs = list(equipe.joueurs.all())
            buteurs += hasard.choices(joueurs, [POIDS_BUTEUR[joueur.poste] for joueur in joueurs], k=score)
        hasard.shuffle(buteurs)
        for joueur in buteurs:
            But.objects.create(match=match, joueur=joueur, minute=next(minutes))
