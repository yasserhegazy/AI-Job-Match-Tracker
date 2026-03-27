from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework.exceptions import AuthenticationFailed

User = get_user_model()


def login_user(*, email: str, password: str) -> "User":
    """Validate credentials and return the user."""
    email = email.lower().strip()

    try:
        user = User.objects.get(email=email)
    except User.DoesNotExist:
        raise AuthenticationFailed("Invalid email or password.") from None

    if not user.check_password(password):
        raise AuthenticationFailed("Invalid email or password.")

    if not user.is_active:
        raise AuthenticationFailed("This account is inactive.")

    user.last_login_at = timezone.now()
    user.save(update_fields=["last_login_at"])

    return user
