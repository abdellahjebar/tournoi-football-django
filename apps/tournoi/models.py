"""Tournament domain models.

Business rules live here, in clean() and in database constraints. Forms apply them
through ModelForm validation and the API through ModelCleanSerializerMixin, so a rule
is written once (docs/adr/0003-regles-metier-dans-les-modeles.md).
"""

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError
from django.db import models
from django.db.models.functions import Lower

NOM_EQUIPE_DEJA_PRIS = "Une équipe porte déjà ce nom."


class Equipe(models.Model):
    nom = models.CharField("nom", max_length=50)
    ville = models.CharField("ville", max_length=100)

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
