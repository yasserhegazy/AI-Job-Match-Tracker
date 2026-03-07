from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.profiles.models import CandidateProfile, ProfileTargetRole

MAX_TARGET_ROLES = 5


@transaction.atomic
def set_target_roles(profile: CandidateProfile, roles_data: list[dict]) -> list[ProfileTargetRole]:
    """Replace all target roles atomically."""
    if len(roles_data) > MAX_TARGET_ROLES:
        raise ValidationError({"roles": f"Maximum {MAX_TARGET_ROLES} target roles allowed."})

    profile.target_roles.all().delete()

    roles = []
    for i, role_data in enumerate(roles_data):
        role_name = role_data.get("role_name", "").strip()
        if not role_name:
            raise ValidationError({"roles": "Role name cannot be empty."})
        roles.append(
            ProfileTargetRole(
                profile=profile,
                role_name=role_name,
                priority=role_data.get("priority", i + 1),
            )
        )

    return ProfileTargetRole.objects.bulk_create(roles)


def add_target_role(profile: CandidateProfile, role_name: str, priority: int | None = None) -> ProfileTargetRole:
    """Add a single target role to the profile."""
    current_count = profile.target_roles.count()
    if current_count >= MAX_TARGET_ROLES:
        raise ValidationError({"roles": f"Maximum {MAX_TARGET_ROLES} target roles allowed."})

    role_name = role_name.strip()
    if not role_name:
        raise ValidationError({"roleName": "Role name cannot be empty."})

    if profile.target_roles.filter(role_name__iexact=role_name).exists():
        raise ValidationError({"roleName": "This role already exists."})

    return ProfileTargetRole.objects.create(
        profile=profile,
        role_name=role_name,
        priority=priority if priority is not None else current_count + 1,
    )


def delete_target_role(profile: CandidateProfile, role_id) -> None:
    """Delete a single target role from the profile."""
    try:
        role = profile.target_roles.get(pk=role_id)
    except ProfileTargetRole.DoesNotExist:
        from rest_framework.exceptions import NotFound

        raise NotFound("Target role not found.") from None
    role.delete()
