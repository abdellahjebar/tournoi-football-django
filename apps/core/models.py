from typing import Any, ClassVar

from django.core.exceptions import NON_FIELD_ERRORS, ValidationError


class ConstraintErrorFieldsMixin:
    """Reports the errors of expression-based constraints on a field.

    Django reports a violated constraint built on expressions (Lower("nom"),
    Least(...), a CheckConstraint) as a non-field error. Mapping its message to a
    field lets forms and the API show it next to that field. Messages left out of
    constraint_error_fields stay non-field errors.
    """

    constraint_error_fields: ClassVar[dict[str, str]] = {}

    def validate_constraints(self, exclude: Any = None) -> None:
        try:
            super().validate_constraints(exclude=exclude)  # type: ignore[misc]
        except ValidationError as error:
            errors = error.update_error_dict({})
            for message in errors.pop(NON_FIELD_ERRORS, []):
                field = next(
                    (champ for texte, champ in self.constraint_error_fields.items() if texte in message.messages),
                    NON_FIELD_ERRORS,
                )
                errors.setdefault(field, []).append(message)
            raise ValidationError(errors) from None
