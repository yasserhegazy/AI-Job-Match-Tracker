from django.contrib.auth import get_user_model

User = get_user_model()


def get_user_by_id(*, user_id):
    """Fetch a user by primary key."""
    try:
        return User.objects.get(pk=user_id, is_active=True)
    except User.DoesNotExist:
        return None


def get_user_by_email(*, email: str):
    """Fetch a user by email."""
    try:
        return User.objects.get(email=email.lower().strip(), is_active=True)
    except User.DoesNotExist:
        return None
