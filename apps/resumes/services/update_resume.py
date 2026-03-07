from apps.resumes.models import BaseResume


def update_resume_metadata(resume: BaseResume, data: dict) -> BaseResume:
    """Update resume metadata (title only for now)."""
    if "title" in data:
        resume.title = data["title"]
    resume.save()
    return resume
