import pytest
from django.contrib.auth import get_user_model
from rest_framework.exceptions import AuthenticationFailed, ValidationError

from apps.accounts.services.login_user import login_user
from apps.accounts.services.register_user import register_user
from apps.accounts.services.reset_password import request_password_reset, reset_password

User = get_user_model()


@pytest.mark.django_db
class TestRegisterUserService:
    def test_register_user_success(self):
        user = register_user(
            email="new@example.com",
            password="securepass123",
            full_name="New User",
        )
        assert user.email == "new@example.com"
        assert user.full_name == "New User"
        assert user.check_password("securepass123")

    def test_register_duplicate_email(self):
        User.objects.create_user(email="dup@example.com", password="pass123")
        with pytest.raises(ValidationError):
            register_user(
                email="dup@example.com",
                password="pass123",
                full_name="Dup User",
            )

    def test_register_empty_email(self):
        with pytest.raises(ValidationError):
            register_user(email="", password="pass123")

    def test_register_empty_password(self):
        with pytest.raises(ValidationError):
            register_user(email="nopass@example.com", password="")


@pytest.mark.django_db
class TestLoginUserService:
    def test_login_success(self):
        User.objects.create_user(
            email="login@example.com",
            password="mypassword123",
        )
        user = login_user(email="login@example.com", password="mypassword123")
        assert user.email == "login@example.com"

    def test_login_wrong_password(self):
        User.objects.create_user(
            email="wrong@example.com",
            password="correctpass",
        )
        with pytest.raises(AuthenticationFailed):
            login_user(email="wrong@example.com", password="wrongpass")

    def test_login_nonexistent_user(self):
        with pytest.raises(AuthenticationFailed):
            login_user(email="ghost@example.com", password="any")

    def test_login_inactive_user(self):
        user = User.objects.create_user(
            email="inactive@example.com",
            password="pass123",
        )
        user.is_active = False
        user.save()
        with pytest.raises(AuthenticationFailed):
            login_user(email="inactive@example.com", password="pass123")

    def test_login_updates_last_login(self):
        User.objects.create_user(
            email="lastlogin@example.com",
            password="pass123",
        )
        user = login_user(email="lastlogin@example.com", password="pass123")
        assert user.last_login_at is not None


@pytest.mark.django_db
class TestResetPasswordService:
    def test_request_reset_existing_email(self):
        User.objects.create_user(email="reset@example.com", password="oldpass")
        result = request_password_reset(email="reset@example.com")
        assert "message" in result

    def test_request_reset_nonexistent_email(self):
        result = request_password_reset(email="nobody@example.com")
        assert "message" in result  # Should not reveal if email exists

    def test_reset_password_valid(self):
        user = User.objects.create_user(email="valid@example.com", password="oldpass")
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(str(user.pk)))
        token = default_token_generator.make_token(user)
        result = reset_password(uid=uid, token=token, new_password="newpass123")
        assert "message" in result
        user.refresh_from_db()
        assert user.check_password("newpass123")

    def test_reset_password_invalid_token(self):
        user = User.objects.create_user(email="badtoken@example.com", password="oldpass")
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(str(user.pk)))
        with pytest.raises(ValidationError):
            reset_password(uid=uid, token="bad-token", new_password="newpass123")
