from rest_framework.exceptions import ValidationError
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    """Custom DRF exception handler following api_contract.md error format."""
    response = exception_handler(exc, context)

    if response is None:
        return response

    if isinstance(exc, ValidationError):
        response.data = {
            "code": "validation_error",
            "message": "The submitted payload is invalid.",
            "errors": exc.detail if isinstance(exc.detail, dict) else {"non_field_errors": exc.detail},
        }
    elif hasattr(exc, "detail"):
        code = getattr(exc, "default_code", "error")
        response.data = {
            "code": code,
            "message": exc.detail if isinstance(exc.detail, str) else str(exc.detail),
        }

    return response
