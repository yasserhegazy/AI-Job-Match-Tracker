import logging

from apps.matching.models import JobAnalysisEvidence, JobAnalysisGap, JobAnalysisStrength

logger = logging.getLogger(__name__)


def map_evidence(job_analysis, job_posting, profile):
    """Create evidence records linking profile items to job requirements."""
    records = []

    # Skill evidence: link matched profile skills to job skills
    required_skill_ids = dict(
        job_posting.job_skills
        .filter(is_required=True)
        .values_list("skill_id", "id")
    )

    for ps in profile.skills.select_related("skill").all():
        if ps.skill_id in required_skill_ids:
            records.append(
                JobAnalysisEvidence(
                    job_analysis=job_analysis,
                    evidence_type="skill",
                    source_entity_type="profile_skill",
                    source_entity_id=ps.id,
                    target_requirement=None,
                    relevance_score=1.0,
                    explanation=f"Profile skill '{ps.skill.display_name}' matches a required job skill.",
                    is_inferred=False,
                )
            )

    # Experience evidence
    for exp in profile.experiences.all():
        records.append(
            JobAnalysisEvidence(
                job_analysis=job_analysis,
                evidence_type="experience",
                source_entity_type="profile_experience",
                source_entity_id=exp.id,
                target_requirement=None,
                relevance_score=None,
                explanation=f"{exp.title} at {exp.company_name}",
                is_inferred=False,
            )
        )

    # Education evidence
    for edu in profile.education.all():
        records.append(
            JobAnalysisEvidence(
                job_analysis=job_analysis,
                evidence_type="education",
                source_entity_type="profile_education",
                source_entity_id=edu.id,
                target_requirement=None,
                relevance_score=None,
                explanation=f"{edu.degree_name} at {edu.institution_name}",
                is_inferred=False,
            )
        )

    # Project evidence
    for project in profile.projects.all():
        records.append(
            JobAnalysisEvidence(
                job_analysis=job_analysis,
                evidence_type="project",
                source_entity_type="profile_project",
                source_entity_id=project.id,
                target_requirement=None,
                relevance_score=None,
                explanation=f"Project: {project.name}",
                is_inferred=False,
            )
        )

    if records:
        JobAnalysisEvidence.objects.bulk_create(records)

    logger.info("Mapped %d evidence records for analysis %s", len(records), job_analysis.id)
    return records


def generate_strengths(job_analysis, scorer_result, job_posting, profile):
    """Generate strength records based on scorer component scores."""
    strengths = []
    components = scorer_result["components"]
    sort = 0

    if components["skills_match"] >= 70:
        strengths.append(
            JobAnalysisStrength(
                job_analysis=job_analysis,
                title="Strong Skills Match",
                description=(
                    f"Your skills match {components['skills_match']:.0f}% "
                    f"of the required skills for this position."
                ),
                category="skills",
                sort_order=sort,
            )
        )
        sort += 1

    if components["experience_match"] >= 80:
        strengths.append(
            JobAnalysisStrength(
                job_analysis=job_analysis,
                title="Sufficient Experience",
                description="Your experience level meets the job requirements.",
                category="experience",
                sort_order=sort,
            )
        )
        sort += 1

    if components["education_match"] >= 80:
        strengths.append(
            JobAnalysisStrength(
                job_analysis=job_analysis,
                title="Education Requirements Met",
                description="Your education qualifications align with the job requirements.",
                category="education",
                sort_order=sort,
            )
        )
        sort += 1

    # List matched skill names
    required_skill_ids = set(
        job_posting.job_skills
        .filter(is_required=True)
        .values_list("skill_id", flat=True)
    )
    profile_skills = {
        ps.skill_id: ps.skill.display_name
        for ps in profile.skills.select_related("skill").all()
    }
    matched_names = sorted(
        name for sid, name in profile_skills.items() if sid in required_skill_ids
    )
    if matched_names:
        strengths.append(
            JobAnalysisStrength(
                job_analysis=job_analysis,
                title="Matching Technical Skills",
                description=f"You have: {', '.join(matched_names)}.",
                category="skills",
                sort_order=sort,
            )
        )

    if strengths:
        JobAnalysisStrength.objects.bulk_create(strengths)
    return strengths


def generate_gaps(job_analysis, scorer_result, job_posting, profile):
    """Generate gap records based on scorer component scores."""
    gaps = []
    components = scorer_result["components"]
    sort = 0

    # Missing skills
    if components["skills_match"] < 100:
        required = dict(
            job_posting.job_skills
            .filter(is_required=True)
            .select_related("skill")
            .values_list("skill_id", "skill__display_name")
        )
        profile_skill_ids = set(
            profile.skills.values_list("skill_id", flat=True)
        )
        missing = {
            name for sid, name in required.items() if sid not in profile_skill_ids
        }
        severity = "high" if components["skills_match"] < 50 else "medium"
        for name in sorted(missing):
            gaps.append(
                JobAnalysisGap(
                    job_analysis=job_analysis,
                    title=f"Missing Skill: {name}",
                    description=f"The job requires '{name}' but it was not found in your profile.",
                    severity=severity,
                    suggestion=f"Consider learning {name} or highlighting relevant experience.",
                    category="skills",
                    sort_order=sort,
                )
            )
            sort += 1

    # Experience gap
    if components["experience_match"] < 100:
        level = job_posting.experience_level or "unspecified"
        actual = profile.years_of_experience or 0
        severity = "critical" if components["experience_match"] < 50 else "medium"
        gaps.append(
            JobAnalysisGap(
                job_analysis=job_analysis,
                title="Experience Gap",
                description=(
                    f"The position requires '{level}' level experience; "
                    f"you have {actual} years."
                ),
                severity=severity,
                suggestion="Highlight relevant projects and transferable skills.",
                category="experience",
                sort_order=sort,
            )
        )
        sort += 1

    # Education gap
    if components["education_match"] < 100:
        severity = "low" if components["education_match"] >= 50 else "medium"
        gaps.append(
            JobAnalysisGap(
                job_analysis=job_analysis,
                title="Education Level Mismatch",
                description="Your education level may not fully meet the stated requirements.",
                severity=severity,
                suggestion="Consider equivalent certifications or emphasize practical experience.",
                category="education",
                sort_order=sort,
            )
        )

    if gaps:
        JobAnalysisGap.objects.bulk_create(gaps)
    return gaps
