from django.contrib.auth import get_user_model
from django.db import IntegrityError
from rest_framework.exceptions import ValidationError

User = get_user_model()


def register_user(*, email: str, password: str, full_name: str = "") -> "User":
    """Register a new user with email and password."""
    email = email.lower().strip()

    if not email:
        raise ValidationError({"email": ["Email is required."]})
    if not password:
        raise ValidationError({"password": ["Password is required."]})

    try:
        user = User.objects.create_user(
            email=email,
            password=password,
            full_name=full_name,
        )
    except IntegrityError as err:
        raise ValidationError({"email": ["A user with this email already exists."]}) from err

    return user
