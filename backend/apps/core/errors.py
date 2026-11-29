"""One error shape for the whole API: {code, message, fields}."""

from django.core.exceptions import PermissionDenied
from django.db import IntegrityError
from django.db.models import ProtectedError
from django.http import Http404
from rest_framework import exceptions
from rest_framework.views import exception_handler as drf_exception_handler


def exception_handler(exc, context):
    if isinstance(exc, (IntegrityError, ProtectedError)):
        exc = exceptions.ValidationError(
            {"non_field_errors": ["This conflicts with another record, or the record is still in use."]}
        )
    if isinstance(exc, Http404):
        exc = exceptions.NotFound()
    elif isinstance(exc, PermissionDenied):
        exc = exceptions.PermissionDenied()

    response = drf_exception_handler(exc, context)
    if response is None:
        return None  # unexpected errors stay a plain 500 with no details

    if isinstance(exc, exceptions.ValidationError):
        detail = response.data
        fields = detail if isinstance(detail, dict) else {"non_field_errors": detail}
        response.data = {"code": "invalid", "message": "Please correct the errors below.", "fields": fields}
    else:
        code = getattr(exc.detail, "code", exc.default_code)
        response.data = {"code": code, "message": str(response.data.get("detail", "")), "fields": {}}
    return response
