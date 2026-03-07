import logging

from django.contrib.auth import get_user_model
from django.contrib.auth.tokens import default_token_generator
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_decode, urlsafe_base64_encode
from rest_framework.exceptions import ValidationError

User = get_user_model()
logger = logging.getLogger(__name__)


def request_password_reset(*, email: str) -> dict:
    """Generate a password reset token. Email sending is stubbed for Sprint 1."""
    email = email.lower().strip()

    try:
        user = User.objects.get(email=email, is_active=True)
    except User.DoesNotExist:
        # Don't reveal whether the email exists
        return {"message": "If an account with that email exists, a reset link has been sent."}

    uid = urlsafe_base64_encode(force_bytes(str(user.pk)))
    token = default_token_generator.make_token(user)

    # Sprint 1: log the token instead of sending email
    logger.info(f"Password reset requested — uid: {uid}, token: {token}")

    return {"message": "If an account with that email exists, a reset link has been sent."}


def reset_password(*, uid: str, token: str, new_password: str) -> dict:
    """Validate reset token and set new password."""
    try:
        user_id = urlsafe_base64_decode(uid).decode()
        user = User.objects.get(pk=user_id, is_active=True)
    except (User.DoesNotExist, ValueError, TypeError) as err:
        raise ValidationError({"token": ["Invalid or expired reset link."]}) from err

    if not default_token_generator.check_token(user, token):
        raise ValidationError({"token": ["Invalid or expired reset link."]})

    user.set_password(new_password)
    user.save(update_fields=["password"])

    return {"message": "Password has been reset successfully."}
