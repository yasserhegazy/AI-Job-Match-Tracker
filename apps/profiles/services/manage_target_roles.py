from django.db import transaction
from rest_framework.exceptions import ValidationError

from apps.profiles.models import CandidateProfile, ProfileTargetRole

MAX_TARGET_ROLES = 5


@transaction.atomic
def set_target_roles(profile: CandidateProfile, roles_data: list[dict]) -> list[ProfileTargetRole]:
    """Replace all target roles atomically."""
    if len(roles_data) > MAX_TARGET_ROLES:
        raise ValidationError(
            {"roles": f"Maximum {MAX_TARGET_ROLES} target roles allowed."}
        )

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
