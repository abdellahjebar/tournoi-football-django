"""Tournament domain models.

Business rules live here, in clean() and in database constraints. Forms apply them
through ModelForm validation and the API through ModelCleanSerializerMixin, so a rule
is written once (docs/adr/0003-regles-metier-dans-les-modeles.md).
"""

from itertools import combinations
from typing import Any, ClassVar

from django.core.exceptions import ValidationError
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import IntegrityError, models, transaction
from django.db.models import Count, F, IntegerField, OuterRef, Q, Subquery, Sum, Window
from django.db.models.functions import Coalesce, Greatest, Least, Lower, Rank

from apps.core.models import ConstraintErrorFieldsMixin

NOM_EQUIPE_DEJA_PRIS = "Une équipe porte déjà ce nom."
MATCH_DEJA_PROGRAMME = "Ces deux équipes ont déjà un match : chaque équipe rencontre chaque autre une seule fois."
MATCH_CONTRE_SOI = "Une équipe ne peut pas jouer contre elle-même."
SCORE_INCOMPLET = "Saisissez les buts des deux équipes, ou aucun si le match n'est pas encore joué."
CAPITAINE_HORS_EQUIPE = "Le capitaine doit être un joueur de l'équipe."
MINUTE_MAX_BUT = 130  # 120 minutes and stoppage time


class EquipeQuerySet(models.QuerySet):
    def avec_effectif(self) -> "EquipeQuerySet":
        """Adds nb_joueurs to each team, still sorted by name.

        Django leaves Meta.ordering out of aggregate queries, so the order is restated here.
        """
        return self.annotate(nb_joueurs=Count("joueurs")).order_by(*Equipe._meta.ordering)

    def classement(self) -> "EquipeQuerySet":
        """Standings computed at read time, in one query (docs/adr/0004-classement-calcule-a-la-lecture.md).

        Each statistic adds the played matches at home and away. Both sides are read by
        subqueries, so they never multiply each other's rows. Teams are sorted by points,
        then goals scored as the statement asks, then name; tied teams share their rang.
        """
        statistiques = {
            nom: _statistique("domicile", domicile) + _statistique("exterieur", exterieur)
            for nom, domicile, exterieur in _par_cote()
        }
        tri = (F("points").desc(), F("buts_marques").desc())
        return (
            self.annotate(**statistiques)
            .annotate(
                points=F("victoires") * Match.POINTS_VICTOIRE
                + F("nuls") * Match.POINTS_NUL
                + F("defaites") * Match.POINTS_DEFAITE,
                difference=F("buts_marques") - F("buts_recus"),
            )
            .annotate(rang=Window(Rank(), order_by=tri))
            .order_by(*tri, Lower("nom"))
        )


def _par_cote() -> list[tuple[str, Any, Any]]:
    """Each statistic, written once for a team at home and once for a team away."""

    def depuis(pour: str, contre: str) -> dict[str, Any]:
        return {
            "joues": Count("pk"),
            "victoires": Count("pk", filter=Q(**{f"{pour}__gt": F(contre)})),
            "nuls": Count("pk", filter=Q(**{pour: F(contre)})),
            "defaites": Count("pk", filter=Q(**{f"{pour}__lt": F(contre)})),
            "buts_marques": Sum(pour),
            "buts_recus": Sum(contre),
        }

    domicile, exterieur = depuis("buts_domicile", "buts_exterieur"), depuis("buts_exterieur", "buts_domicile")
    return [(nom, domicile[nom], exterieur[nom]) for nom in domicile]


def _statistique(cote: str, expression: Any) -> Coalesce:
    """One statistic of the team over its played matches on one side (0 without any)."""
    equipe = f"equipe_{cote}"
    matchs = Match.objects.joues().filter(**{equipe: OuterRef("pk")}).order_by().values(equipe)
    valeur = Subquery(matchs.annotate(valeur=expression).values("valeur"), output_field=IntegerField())
    return Coalesce(valeur, 0, output_field=IntegerField())


class Equipe(ConstraintErrorFieldsMixin, models.Model):
    MAX_JOUEURS = 11
    constraint_error_fields: ClassVar[dict[str, str]] = {NOM_EQUIPE_DEJA_PRIS: "nom"}

    nom = models.CharField("nom", max_length=50)
    ville = models.CharField("ville", max_length=100)
    # One captain per team, and a player captains one team at most. Must play in the team (clean);
    # cleared when the captain leaves the team (Joueur.save) or is deleted (SET_NULL).
    capitaine = models.OneToOneField(
        "Joueur",
        verbose_name="capitaine",
        related_name="equipe_capitaine",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    objects = EquipeQuerySet.as_manager()

    class Meta:
        verbose_name = "équipe"
        verbose_name_plural = "équipes"
        ordering = (Lower("nom"),)
        constraints = (
            models.UniqueConstraint(
                Lower("nom"),
                name="equipe_nom_unique_sans_casse",
                violation_error_message=NOM_EQUIPE_DEJA_PRIS,
            ),
        )

    def __str__(self) -> str:
        return self.nom

    def clean(self) -> None:
        if self.capitaine_id is not None and (self.pk is None or self.capitaine.equipe_id != self.pk):
            raise ValidationError({"capitaine": CAPITAINE_HORS_EQUIPE}, code="capitaine_hors_equipe")

    def valider_ajout(self, joueur: "Joueur") -> None:
        """Refuse a player who would take the team beyond MAX_JOUEURS.

        The player is not counted twice when already in the team, so a player of a
        full team can still be edited.
        """
        autres = self.joueurs.exclude(pk=joueur.pk) if joueur.pk else self.joueurs.all()
        if autres.count() >= self.MAX_JOUEURS:
            raise ValidationError(
                {"equipe": f"{self.nom} compte déjà {self.MAX_JOUEURS} joueurs, le maximum pour une équipe."},
                code="equipe_complete",
            )


class Poste(models.TextChoices):
    GARDIEN = "gardien", "Gardien"
    DEFENSEUR = "defenseur", "Défenseur"
    MILIEU = "milieu", "Milieu"
    ATTAQUANT = "attaquant", "Attaquant"


class JoueurQuerySet(models.QuerySet):
    def buteurs(self) -> "JoueurQuerySet":
        """Players who scored, with nb_buts, the best scorers first."""
        return (
            self.annotate(nb_buts=Count("buts"))
            .filter(nb_buts__gt=0)
            .select_related("equipe")
            .order_by("-nb_buts", Lower("nom"), "pk")
        )


class Joueur(models.Model):
    nom = models.CharField("nom", max_length=100)
    poste = models.CharField("poste", max_length=10, choices=Poste.choices)
    # Optional: players are created first, then assigned (steps 2 and 3 of the statement).
    # Deleting a team frees its players instead of deleting them.
    equipe = models.ForeignKey(
        Equipe,
        verbose_name="équipe",
        related_name="joueurs",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    objects = JoueurQuerySet.as_manager()

    class Meta:
        verbose_name = "joueur"
        verbose_name_plural = "joueurs"
        ordering = (Lower("nom"),)
        constraints = (models.CheckConstraint(check=models.Q(poste__in=Poste.values), name="joueur_poste_valide"),)

    def __str__(self) -> str:
        return self.nom

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Check the team limit again under a lock on the team row.

        clean() runs before saving, outside any lock: two requests could both see 10
        players and both add one. Locking the team (SELECT ... FOR UPDATE) makes them
        wait for each other, so the second one counts the first one's player.
        """
        ajout = self._state.adding
        with transaction.atomic():
            if self.equipe_id is not None:
                Equipe.objects.select_for_update().get(pk=self.equipe_id).valider_ajout(self)
            super().save(*args, **kwargs)
            if not ajout:
                # A captain who leaves their team stops being its captain.
                Equipe.objects.filter(capitaine=self).exclude(pk=self.equipe_id).update(capitaine=None)

    def clean(self) -> None:
        if self.equipe_id is not None:
            self.equipe.valider_ajout(self)


class MatchQuerySet(models.QuerySet):
    def joues(self) -> "MatchQuerySet":
        return self.filter(buts_domicile__isnull=False)

    def a_jouer(self) -> "MatchQuerySet":
        return self.filter(buts_domicile__isnull=True)

    def generer_calendrier(self) -> int:
        """Adds the missing matches so that each team meets every other team once.

        Existing matches are kept, whichever team plays at home, so running it again
        after adding a team only adds that team's matches. Home and away alternate, so
        each team plays about half its matches at home. A pair added at the same moment
        by another request is skipped by the database. Returns the number of matches added.
        """
        equipes = list(Equipe.objects.order_by("pk").values_list("pk", flat=True))
        existantes = {frozenset(paire) for paire in Match.objects.values_list("equipe_domicile", "equipe_exterieur")}
        nouveaux = [
            Match(equipe_domicile_id=a, equipe_exterieur_id=b)
            if (i + j) % 2 == 0
            else Match(equipe_domicile_id=b, equipe_exterieur_id=a)
            for (i, a), (j, b) in combinations(enumerate(equipes), 2)
            if frozenset((a, b)) not in existantes
        ]
        Match.objects.bulk_create(nouveaux, ignore_conflicts=True)
        return len(nouveaux)


class Match(ConstraintErrorFieldsMixin, models.Model):
    """A match between two teams. Empty scores mean the match is not played yet.

    Each pair of teams meets once, whichever team plays at home.
    """

    equipe_domicile = models.ForeignKey(
        Equipe, verbose_name="équipe à domicile", related_name="matchs_domicile", on_delete=models.PROTECT
    )
    equipe_exterieur = models.ForeignKey(
        Equipe, verbose_name="équipe à l'extérieur", related_name="matchs_exterieur", on_delete=models.PROTECT
    )
    buts_domicile = models.PositiveSmallIntegerField("buts à domicile", null=True, blank=True)
    buts_exterieur = models.PositiveSmallIntegerField("buts à l'extérieur", null=True, blank=True)
    date = models.DateField("date", null=True, blank=True)
    buteurs = models.ManyToManyField(
        "Joueur", verbose_name="buteurs", through="But", related_name="matchs_marques", blank=True
    )

    # Points per result, as the statement sets them. The standings read them from here.
    POINTS_VICTOIRE = 3
    POINTS_NUL = 1
    POINTS_DEFAITE = 0

    objects = MatchQuerySet.as_manager()

    constraint_error_fields: ClassVar[dict[str, str]] = {
        MATCH_DEJA_PROGRAMME: "equipe_exterieur",
        MATCH_CONTRE_SOI: "equipe_exterieur",
    }

    class Meta:
        verbose_name = "match"
        verbose_name_plural = "matchs"
        ordering = (F("date").asc(nulls_last=True), "pk")
        constraints = (
            models.CheckConstraint(
                check=~Q(equipe_domicile=F("equipe_exterieur")),
                name="match_equipes_differentes",
                violation_error_message=MATCH_CONTRE_SOI,
            ),
            models.CheckConstraint(
                check=Q(buts_domicile__isnull=True, buts_exterieur__isnull=True)
                | Q(buts_domicile__isnull=False, buts_exterieur__isnull=False),
                name="match_score_complet_ou_vide",
                violation_error_message=SCORE_INCOMPLET,
            ),
            models.UniqueConstraint(
                Least("equipe_domicile", "equipe_exterieur"),
                Greatest("equipe_domicile", "equipe_exterieur"),
                name="match_paire_unique",
                violation_error_message=MATCH_DEJA_PROGRAMME,
            ),
        )

    def __str__(self) -> str:
        if self.joue:
            return f"{self.equipe_domicile} {self.buts_domicile} - {self.buts_exterieur} {self.equipe_exterieur}"
        return f"{self.equipe_domicile} - {self.equipe_exterieur} (à jouer)"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Report a pair created meanwhile by another request like a validation error."""
        try:
            with transaction.atomic():
                super().save(*args, **kwargs)
        except IntegrityError as error:
            if "match_paire_unique" not in str(error):
                raise
            raise ValidationError({"equipe_exterieur": MATCH_DEJA_PROGRAMME}, code="unique") from error

    @property
    def joue(self) -> bool:
        return self.buts_domicile is not None

    def score_de(self, equipe_id: int) -> int | None:
        return self.buts_domicile if equipe_id == self.equipe_domicile_id else self.buts_exterieur

    def clean(self) -> None:
        """The score and the teams must stay consistent with the scorers already entered."""
        if self.pk is None:
            return
        par_equipe = dict(self.buts.values_list("equipe").annotate(n=Count("pk")).values_list("equipe", "n"))
        if not par_equipe:
            return
        if set(par_equipe) - {self.equipe_domicile_id, self.equipe_exterieur_id}:
            raise ValidationError(
                {"equipe_domicile": "Ce match a des buteurs : ses équipes ne peuvent plus changer."}, code="buteurs"
            )
        if not self.joue:
            raise ValidationError(
                {"buts_domicile": "Ce match a des buteurs : supprimez-les avant d'effacer le score."}, code="buteurs"
            )
        for champ, equipe_id in (
            ("buts_domicile", self.equipe_domicile_id),
            ("buts_exterieur", self.equipe_exterieur_id),
        ):
            saisis = par_equipe.get(equipe_id, 0)
            if self.score_de(equipe_id) < saisis:
                raise ValidationError(
                    {
                        champ: f"{saisis} buteur{'s' if saisis > 1 else ''} saisi{'s' if saisis > 1 else ''} : "
                        "le score ne peut pas être inférieur."
                    },
                    code="buteurs",
                )


class But(models.Model):
    """A goal: links a match and its scorer (Match.buteurs, a many-to-many relation through this model).

    The team the goal counts for is kept, so a goal stays with its team if the player moves later.
    A goal is not edited: a wrong one is deleted and entered again.
    """

    match = models.ForeignKey(Match, verbose_name="match", related_name="buts", on_delete=models.CASCADE)
    joueur = models.ForeignKey(Joueur, verbose_name="buteur", related_name="buts", on_delete=models.PROTECT)
    # Taken from the scorer when the goal is entered (blank: full_clean checks fields before clean() sets it).
    equipe = models.ForeignKey(
        Equipe, verbose_name="équipe", related_name="buts", on_delete=models.PROTECT, editable=False, blank=True
    )
    minute = models.PositiveSmallIntegerField(
        "minute", validators=[MinValueValidator(1), MaxValueValidator(MINUTE_MAX_BUT)]
    )

    class Meta:
        verbose_name = "but"
        verbose_name_plural = "buts"
        ordering = ("minute", "pk")
        constraints = (
            models.CheckConstraint(check=Q(minute__gte=1, minute__lte=MINUTE_MAX_BUT), name="but_minute_valide"),
        )

    def __str__(self) -> str:
        return f"{self.joueur} ({self.minute}e)"

    def save(self, *args: Any, **kwargs: Any) -> None:
        """Check the score again under a lock on the match: two goals entered at once cannot exceed it."""
        with transaction.atomic():
            self._valider(Match.objects.select_for_update().get(pk=self.match_id))
            super().save(*args, **kwargs)

    def clean(self) -> None:
        if self.match_id is None or self.joueur_id is None:
            return
        self._valider(self.match)

    def _valider(self, match: Match) -> None:
        if self._state.adding:
            self.equipe_id = self.joueur.equipe_id
        if not match.joue:
            raise ValidationError({"match": "Saisissez d'abord le score de ce match."}, code="match_a_jouer")
        if self.equipe_id not in (match.equipe_domicile_id, match.equipe_exterieur_id):
            raise ValidationError(
                {"joueur": "Le buteur doit jouer dans l'une des deux équipes du match."}, code="buteur_hors_match"
            )
        deja = match.buts.filter(equipe_id=self.equipe_id).exclude(pk=self.pk).count()
        score = match.score_de(self.equipe_id)
        if deja >= score:
            equipe = match.equipe_domicile if self.equipe_id == match.equipe_domicile_id else match.equipe_exterieur
            raise ValidationError(
                {
                    "joueur": f"Les {score} but{'s' if score > 1 else ''} de {equipe} ont déjà leur buteur."
                    if score
                    else f"{equipe} n'a pas marqué dans ce match."
                },
                code="buts_complets",
            )
