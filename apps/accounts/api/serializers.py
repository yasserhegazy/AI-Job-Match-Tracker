from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True, min_length=8)
    fullName = serializers.CharField(source="full_name", max_length=255, required=False, default="")

    def validate_password(self, value):
        validate_password(value)
        return value


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(write_only=True)


class ForgotPasswordSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ResetPasswordSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()
    password = serializers.CharField(write_only=True, min_length=8)

    def validate_password(self, value):
        validate_password(value)
        return value


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField()


class UserResponseSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    isEmailVerified = serializers.BooleanField(source="is_email_verified")
    createdAt = serializers.DateTimeField(source="created_at")

    class Meta:
        model = User
        fields = ["id", "email", "fullName", "isEmailVerified", "createdAt"]
        read_only_fields = fields


class MeResponseSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    isEmailVerified = serializers.BooleanField(source="is_email_verified")

    class Meta:
        model = User
        fields = ["id", "email", "fullName", "isEmailVerified"]
        read_only_fields = fields
