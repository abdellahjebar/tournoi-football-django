"""One error format for the whole API.

Every error response has the same shape, so clients handle errors in one place:

    {"error": {"status": 400, "code": "invalid", "message": "...", "details": {...}}}

Django's ValidationError (raised by model.full_clean() in business rules) is turned
into a 400 like DRF's own, so a rule enforced in the model reads the same through the API.
Django's ProtectedError (deleting a row that others depend on) becomes a 409.
"""

from typing import Any

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db.models import ProtectedError
from rest_framework import exceptions
from rest_framework.response import Response
from rest_framework.views import exception_handler


class Conflict(exceptions.APIException):
    status_code = 409
    default_code = "protected"
    default_detail = "Suppression impossible : d'autres données en dépendent."


def protected_message(exc: ProtectedError) -> str:
    """Says what blocks the deletion, such as « Suppression impossible : 3 matchs en dépendent. »"""
    objets = list(exc.protected_objects)
    if not objets:
        return str(Conflict.default_detail)
    meta = objets[0]._meta
    if len(objets) == 1:
        return f"Suppression impossible : 1 {meta.verbose_name} en dépend."
    return f"Suppression impossible : {len(objets)} {meta.verbose_name_plural} en dépendent."


def api_exception_handler(exc: Exception, context: dict[str, Any]) -> Response | None:
    if isinstance(exc, DjangoValidationError):
        detail = exc.message_dict if hasattr(exc, "error_dict") else {"non_field_errors": exc.messages}
        exc = exceptions.ValidationError(detail=detail)
    elif isinstance(exc, ProtectedError):
        exc = Conflict(detail=protected_message(exc))

    response = exception_handler(exc, context)
    if response is None:
        # Unhandled error: let Django return a 500 and log it.
        return None

    if isinstance(exc, exceptions.ValidationError):
        code, message, details = "invalid", "Les données envoyées ne sont pas valides.", response.data
    else:
        detail = getattr(exc, "detail", None)
        code = detail.code if hasattr(detail, "code") else getattr(exc, "default_code", "error")
        message, details = str(detail) if detail is not None else str(exc), None

    response.data = {
        "error": {
            "status": response.status_code,
            "code": code,
            "message": message,
            "details": details,
        }
    }
    return response
