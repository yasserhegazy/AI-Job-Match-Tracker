from rest_framework.exceptions import ValidationError

from apps.profiles.selectors.profile_queries import get_profile_by_user
from apps.resumes.models import BaseResume
from shared.storage.file_service import save_uploaded_file
from shared.storage.validators import (
    MAX_RESUMES_PER_USER,
    validate_file_size,
    validate_file_type,
)


def upload_resume(user, file, title: str) -> BaseResume:
    """Upload a new base resume."""
    validate_file_type(file)
    validate_file_size(file)

    active_count = user.resumes.filter(archived_at__isnull=True).count()
    if active_count >= MAX_RESUMES_PER_USER:
        raise ValidationError(
            {"file": f"Maximum {MAX_RESUMES_PER_USER} active resumes allowed."}
        )

    profile = get_profile_by_user(user)
    if not profile:
        from apps.profiles.services.create_profile import create_profile
        profile = create_profile(user)

    file_info = save_uploaded_file(file, "resumes", str(user.id))

    is_first = not user.resumes.filter(archived_at__isnull=True).exists()

    resume = BaseResume.objects.create(
        user=user,
        profile=profile,
        title=title or file.name,
        file_name=file_info["file_name"],
        file_path=file_info["file_path"],
        file_type=file_info["file_type"],
        file_size_bytes=file_info["file_size_bytes"],
        checksum=file_info["checksum"],
        is_default=is_first,
        parsing_status="pending",
    )
    return resume
