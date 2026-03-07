from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from apps.profiles.models import CandidateProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_candidate_profile(sender, instance, created, **kwargs):
    """Auto-create a CandidateProfile when a new User is created."""
    if created:
        CandidateProfile.objects.create(
            user=instance,
            full_name=instance.full_name or "",
        )
