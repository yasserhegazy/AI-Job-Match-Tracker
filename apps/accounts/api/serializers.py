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
        read_only_fields = ["id", "email", "fullName", "isEmailVerified", "createdAt"]


class MeResponseSerializer(serializers.ModelSerializer):
    fullName = serializers.CharField(source="full_name")
    isEmailVerified = serializers.BooleanField(source="is_email_verified")
    profileCompleted = serializers.SerializerMethodField()
    defaultResumeId = serializers.SerializerMethodField()
    connectedProviders = serializers.SerializerMethodField()
    permissions = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = [
            "id",
            "email",
            "fullName",
            "isEmailVerified",
            "profileCompleted",
            "defaultResumeId",
            "connectedProviders",
            "permissions",
        ]
        read_only_fields = [
            "id",
            "email",
            "fullName",
            "isEmailVerified",
            "profileCompleted",
            "defaultResumeId",
            "connectedProviders",
            "permissions",
        ]

    def get_profileCompleted(self, obj) -> bool:
        from apps.profiles.selectors.profile_queries import get_profile_by_user, is_profile_completed

        profile = self.context.get("profile")
        if profile is None:
            profile = get_profile_by_user(obj)
        if not profile:
            return False
        return is_profile_completed(profile)

    def get_defaultResumeId(self, obj):
        from apps.resumes.selectors.resume_queries import get_default_resume

        default_resume = self.context.get("default_resume")
        if default_resume is None:
            default_resume = get_default_resume(obj)
        resume = default_resume
        return str(resume.id) if resume else None

    def get_connectedProviders(self, obj) -> list[str]:
        # Will resolve from integrations module in Sprint 4
        return []

    def get_permissions(self, obj) -> list[str]:
        return []
