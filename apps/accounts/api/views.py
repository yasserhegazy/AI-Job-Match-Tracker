from django.core.exceptions import ObjectDoesNotExist
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from apps.accounts.selectors.user_queries import get_active_user_for_me
from apps.accounts.services.login_user import login_user
from apps.accounts.services.register_user import register_user
from apps.accounts.services.reset_password import request_password_reset, reset_password

from .serializers import (
    ForgotPasswordSerializer,
    LoginSerializer,
    LogoutSerializer,
    MeResponseSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    UserResponseSerializer,
)


class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = register_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
            full_name=serializer.validated_data.get("full_name", ""),
        )

        tokens = RefreshToken.for_user(user)
        user_data = UserResponseSerializer(user).data

        return Response(
            {
                "user": user_data,
                "access": str(tokens.access_token),
                "refresh": str(tokens),
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        user = login_user(
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )

        tokens = RefreshToken.for_user(user)
        user_data = UserResponseSerializer(user).data

        return Response(
            {
                "user": user_data,
                "access": str(tokens.access_token),
                "refresh": str(tokens),
            },
            status=status.HTTP_200_OK,
        )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
        except TokenError:
            pass  # Token is already invalid — treat as successful logout

        return Response(status=status.HTTP_204_NO_CONTENT)


class RefreshView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        refresh_token = request.data.get("refresh")
        if not refresh_token:
            return Response(
                {"code": "validation_error", "message": "Refresh token is required."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            token = RefreshToken(refresh_token)
            return Response(
                {
                    "access": str(token.access_token),
                    "refresh": str(token),
                },
                status=status.HTTP_200_OK,
            )
        except TokenError:
            return Response(
                {"code": "token_invalid", "message": "Token is invalid or expired."},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class ForgotPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = request_password_reset(email=serializer.validated_data["email"])
        return Response(result, status=status.HTTP_200_OK)


class ResetPasswordView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        result = reset_password(
            uid=serializer.validated_data["uid"],
            token=serializer.validated_data["token"],
            new_password=serializer.validated_data["password"],
        )
        return Response(result, status=status.HTTP_200_OK)


class GoogleAuthView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        return Response(
            {"code": "not_implemented", "message": "Google authentication is not yet available."},
            status=status.HTTP_501_NOT_IMPLEMENTED,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        profile = None
        user = get_active_user_for_me(user_id=request.user.id) or request.user
        try:
            profile = user.profile
        except ObjectDoesNotExist:
            profile = None
        default_resume = next(
            (resume for resume in user.resumes.all() if resume.is_default and resume.archived_at is None),
            None,
        )
        serializer = MeResponseSerializer(
            user,
            context={"profile": profile, "default_resume": default_resume},
        )
        return Response(serializer.data, status=status.HTTP_200_OK)
