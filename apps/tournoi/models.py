"""Tournament domain models.

Business rules live here, in clean() and in database constraints. Forms apply them
through ModelForm validation and the API through ModelCleanSerializerMixin, so a rule
is written once (docs/adr/0003-regles-metier-dans-les-modeles.md).
"""

from typing import Any

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import models, transaction
from django.db.models import Count
from django.db.models.functions import Lower

NOM_EQUIPE_DEJA_PRIS = "Une équipe porte déjà ce nom."


class EquipeQuerySet(models.QuerySet):
    def avec_effectif(self) -> "EquipeQuerySet":
        """Adds nb_joueurs to each team, still sorted by name.

        Django leaves Meta.ordering out of aggregate queries, so the order is restated here.
        """
        return self.annotate(nb_joueurs=Count("joueurs")).order_by(*Equipe._meta.ordering)


class Equipe(models.Model):
    MAX_JOUEURS = 11

    nom = models.CharField("nom", max_length=50)
    ville = models.CharField("ville", max_length=100)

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

    def validate_constraints(self, exclude: set[str] | None = None) -> None:
        """Report the case-insensitive name uniqueness on the nom field.

        Django reports a violated expression-based constraint as a non-field error;
        attaching it to nom lets forms and the API show it next to the field.
        """
        try:
            super().validate_constraints(exclude=exclude)
        except ValidationError as error:
            errors = error.update_error_dict({})
            for message in errors.pop(NON_FIELD_ERRORS, []):
                field = "nom" if NOM_EQUIPE_DEJA_PRIS in message.messages else NON_FIELD_ERRORS
                errors.setdefault(field, []).append(message)
            raise ValidationError(errors) from None


class Poste(models.TextChoices):
    GARDIEN = "gardien", "Gardien"
    DEFENSEUR = "defenseur", "Défenseur"
    MILIEU = "milieu", "Milieu"
    ATTAQUANT = "attaquant", "Attaquant"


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
        with transaction.atomic():
            if self.equipe_id is not None:
                Equipe.objects.select_for_update().get(pk=self.equipe_id).valider_ajout(self)
            super().save(*args, **kwargs)

    def clean(self) -> None:
        if self.equipe_id is not None:
            self.equipe.valider_ajout(self)
