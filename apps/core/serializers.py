"""Serializer helpers shared by every app."""

import copy
from typing import Any

from django.core.exceptions import NON_FIELD_ERRORS
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.settings import api_settings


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
            detail = serializers.as_serializer_error(error)
            # Django files errors on no field under "__all__"; the API reads them under non_field_errors.
            if NON_FIELD_ERRORS in detail:
                detail[api_settings.NON_FIELD_ERRORS_KEY] = detail.pop(NON_FIELD_ERRORS)
            raise serializers.ValidationError(detail) from error
        return attrs
