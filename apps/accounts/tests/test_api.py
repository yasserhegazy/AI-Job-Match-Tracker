import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def user(db):
    return User.objects.create_user(
        email="testuser@example.com",
        password="testpass123",
        full_name="Test User",
    )


@pytest.fixture
def auth_client(api_client, user):
    tokens = RefreshToken.for_user(user)
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {tokens.access_token}")
    api_client._refresh_token = str(tokens)
    return api_client


# ── Register ──────────────────────────────────────


@pytest.mark.django_db
class TestRegisterAPI:
    def test_register_success(self, api_client):
        response = api_client.post(
            "/api/v1/auth/register",
            {
                "email": "newuser@example.com",
                "password": "strongpass123",
                "full_name": "New User",
            },
        )
        assert response.status_code == 201
        assert "access" in response.data
        assert "refresh" in response.data
        assert response.data["user"]["email"] == "newuser@example.com"

    def test_register_duplicate_email(self, api_client, user):
        response = api_client.post(
            "/api/v1/auth/register",
            {
                "email": "testuser@example.com",
                "password": "anotherpass123",
                "full_name": "Another User",
            },
        )
        assert response.status_code == 400

    def test_register_missing_email(self, api_client):
        response = api_client.post(
            "/api/v1/auth/register",
            {
                "password": "pass123",
                "full_name": "No Email",
            },
        )
        assert response.status_code == 400

    def test_register_missing_password(self, api_client):
        response = api_client.post(
            "/api/v1/auth/register",
            {
                "email": "nopass@example.com",
                "full_name": "No Pass",
            },
        )
        assert response.status_code == 400


# ── Login ──────────────────────────────────────────


@pytest.mark.django_db
class TestLoginAPI:
    def test_login_success(self, api_client, user):
        response = api_client.post(
            "/api/v1/auth/login",
            {
                "email": "testuser@example.com",
                "password": "testpass123",
            },
        )
        assert response.status_code == 200
        assert "access" in response.data
        assert "refresh" in response.data

    def test_login_wrong_password(self, api_client, user):
        response = api_client.post(
            "/api/v1/auth/login",
            {
                "email": "testuser@example.com",
                "password": "wrongpassword",
            },
        )
        assert response.status_code == 401

    def test_login_nonexistent_user(self, api_client):
        response = api_client.post(
            "/api/v1/auth/login",
            {
                "email": "nobody@example.com",
                "password": "pass123",
            },
        )
        assert response.status_code == 401

    def test_login_missing_fields(self, api_client):
        response = api_client.post("/api/v1/auth/login", {})
        assert response.status_code == 400


# ── Logout ─────────────────────────────────────────


@pytest.mark.django_db
class TestLogoutAPI:
    def test_logout_success(self, auth_client):
        response = auth_client.post(
            "/api/v1/auth/logout",
            {
                "refresh": auth_client._refresh_token,
            },
        )
        assert response.status_code == 204

    def test_logout_unauthenticated(self, api_client):
        response = api_client.post("/api/v1/auth/logout", {"refresh": "fake"})
        assert response.status_code == 401


# ── Refresh ────────────────────────────────────────


@pytest.mark.django_db
class TestRefreshAPI:
    def test_refresh_success(self, api_client, user):
        tokens = RefreshToken.for_user(user)
        response = api_client.post(
            "/api/v1/auth/refresh",
            {
                "refresh": str(tokens),
            },
        )
        assert response.status_code == 200
        assert "access" in response.data

    def test_refresh_invalid_token(self, api_client):
        response = api_client.post(
            "/api/v1/auth/refresh",
            {
                "refresh": "invalid-token",
            },
        )
        assert response.status_code == 401

    def test_refresh_missing_token(self, api_client):
        response = api_client.post("/api/v1/auth/refresh", {})
        assert response.status_code == 400


# ── Forgot Password ───────────────────────────────


@pytest.mark.django_db
class TestForgotPasswordAPI:
    def test_forgot_password_existing_email(self, api_client, user):
        response = api_client.post(
            "/api/v1/auth/forgot-password",
            {
                "email": "testuser@example.com",
            },
        )
        assert response.status_code == 200
        assert "message" in response.data

    def test_forgot_password_nonexistent_email(self, api_client):
        response = api_client.post(
            "/api/v1/auth/forgot-password",
            {
                "email": "ghost@example.com",
            },
        )
        assert response.status_code == 200  # Must not reveal

    def test_forgot_password_missing_email(self, api_client):
        response = api_client.post("/api/v1/auth/forgot-password", {})
        assert response.status_code == 400


# ── Reset Password ─────────────────────────────────


@pytest.mark.django_db
class TestResetPasswordAPI:
    def test_reset_password_valid(self, api_client, user):
        from django.contrib.auth.tokens import default_token_generator
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(str(user.pk)))
        token = default_token_generator.make_token(user)

        response = api_client.post(
            "/api/v1/auth/reset-password",
            {
                "uid": uid,
                "token": token,
                "password": "brandnewpass123",
            },
        )
        assert response.status_code == 200
        user.refresh_from_db()
        assert user.check_password("brandnewpass123")

    def test_reset_password_invalid_token(self, api_client, user):
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode

        uid = urlsafe_base64_encode(force_bytes(str(user.pk)))
        response = api_client.post(
            "/api/v1/auth/reset-password",
            {
                "uid": uid,
                "token": "bad-token",
                "password": "newpass123",
            },
        )
        assert response.status_code == 400


# ── Google Auth ────────────────────────────────────


@pytest.mark.django_db
class TestGoogleAuthAPI:
    def test_google_auth_returns_501(self, api_client):
        response = api_client.post("/api/v1/auth/google")
        assert response.status_code == 501


# ── Me ─────────────────────────────────────────────


@pytest.mark.django_db
class TestMeAPI:
    def test_me_authenticated(self, auth_client, user):
        response = auth_client.get("/api/v1/me")
        assert response.status_code == 200
        assert response.data["email"] == user.email

    def test_me_unauthenticated(self, api_client):
        response = api_client.get("/api/v1/me")
        assert response.status_code == 401
