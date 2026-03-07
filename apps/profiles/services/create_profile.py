from apps.profiles.models import CandidateProfile


def create_profile(user) -> CandidateProfile:
    """Create a profile for a user. Idempotent — returns existing if present."""
    profile, _ = CandidateProfile.objects.get_or_create(
        user=user,
        defaults={"full_name": user.full_name or ""},
    )
    return profile


def update_profile(profile: CandidateProfile, data: dict) -> CandidateProfile:
    """Update profile basic fields."""
    allowed_fields = {
        "full_name",
        "headline",
        "summary",
        "location_text",
        "country_code",
        "years_of_experience",
        "work_mode_preference",
        "linkedin_url",
        "github_url",
        "portfolio_url",
    }
    for field, value in data.items():
        if field in allowed_fields:
            setattr(profile, field, value)
    profile.save()
    return profile
