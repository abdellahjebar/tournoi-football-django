"""Serializer helpers shared by every app."""

import copy
from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers


class ModelCleanSerializerMixin:
    """Validates through the model's full_clean(), after the serializer's own checks.

    Business rules live in the models (clean() and constraints). ModelForms already run
    them; this mixin makes the API run them too, so each rule is written once and the
    errors read the same in both places (docs/adr/0003-regles-metier-dans-les-modeles.md).
    """

    def validate(self, attrs: dict[str, Any]) -> dict[str, Any]:
        attrs = super().validate(attrs)
        instance = copy.copy(self.instance) if self.instance is not None else self.Meta.model()
        for field, value in attrs.items():
            setattr(instance, field, value)
        try:
            instance.full_clean()
        except DjangoValidationError as error:
            raise serializers.ValidationError(serializers.as_serializer_error(error)) from error
        return attrs
