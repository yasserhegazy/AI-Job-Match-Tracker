import pytest
from django.contrib.auth import get_user_model
from apps.accounts.managers import UserManager

User = get_user_model()


@pytest.mark.django_db
class TestUserModel:
    def test_create_user(self):
        user = User.objects.create_user(
            email="test@example.com",
            password="testpass123",
            full_name="Test User",
        )
        assert user.email == "test@example.com"
        assert user.full_name == "Test User"
        assert user.check_password("testpass123")
        assert user.is_active is True
        assert user.is_staff is False
        assert user.is_email_verified is False

    def test_create_user_with_uuid_pk(self):
        user = User.objects.create_user(email="uuid@example.com", password="testpass123")
        assert user.pk is not None
        assert len(str(user.pk)) == 36  # UUID format

    def test_create_user_no_email_raises(self):
        with pytest.raises(ValueError, match="Email"):
            User.objects.create_user(email="", password="testpass123")

    def test_create_superuser(self):
        admin = User.objects.create_superuser(
            email="admin@example.com",
            password="adminpass123",
        )
        assert admin.is_staff is True
        assert admin.is_superuser is True
        assert admin.is_active is True

    def test_create_superuser_not_staff_raises(self):
        with pytest.raises(ValueError):
            User.objects.create_superuser(
                email="admin2@example.com",
                password="adminpass123",
                is_staff=False,
            )

    def test_create_superuser_not_superuser_raises(self):
        with pytest.raises(ValueError):
            User.objects.create_superuser(
                email="admin3@example.com",
                password="adminpass123",
                is_superuser=False,
            )

    def test_email_normalized(self):
        user = User.objects.create_user(
            email="Test@EXAMPLE.com",
            password="testpass123",
        )
        assert user.email == "Test@example.com"

    def test_str_representation(self):
        user = User.objects.create_user(email="str@example.com", password="testpass123")
        assert str(user) == "str@example.com"

    def test_user_nullable_password(self):
        """Users from OAuth could have no password."""
        user = User(email="oauth@example.com")
        user.set_unusable_password()
        user.save()
        assert user.has_usable_password() is False
