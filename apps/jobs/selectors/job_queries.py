from django.db.models import Q, QuerySet

from apps.jobs.models import JobKeyword, JobParseRun, JobPosting, JobRequirement, JobSkill


def get_user_jobs(
    *,
    user,
    status_filter: str = "active",
    search: str = "",
) -> QuerySet[JobPosting]:
    """Return filtered and searchable job postings for a user.

    Args:
        user: The authenticated user.
        status_filter: One of 'active', 'archived', 'all'.
        search: Free-text search on title and company_name.
    """
    qs = JobPosting.objects.filter(user=user)

    if status_filter == "active":
        qs = qs.filter(is_archived=False)
    elif status_filter == "archived":
        qs = qs.filter(is_archived=True)
    # 'all' returns everything

    if search:
        qs = qs.filter(Q(title__icontains=search) | Q(company_name__icontains=search))

    return qs


def get_job_detail(*, user, job_id) -> JobPosting | None:
    """Return a single job posting owned by the user, or None."""
    try:
        return JobPosting.objects.get(pk=job_id, user=user)
    except JobPosting.DoesNotExist:
        return None


def get_job_requirements(*, job_posting: JobPosting) -> QuerySet[JobRequirement]:
    """Return all requirements for a job posting."""
    return job_posting.requirements.all()


def get_job_skills(*, job_posting: JobPosting) -> QuerySet[JobSkill]:
    """Return all skills for a job posting with related skill data."""
    return job_posting.job_skills.select_related("skill").all()


def get_job_keywords(*, job_posting: JobPosting) -> QuerySet[JobKeyword]:
    """Return all keywords for a job posting."""
    return job_posting.keywords.all()


def get_parse_runs(*, job_posting: JobPosting) -> QuerySet[JobParseRun]:
    """Return all parse runs for a job posting, newest first."""
    return job_posting.parse_runs.all()
