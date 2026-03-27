import logging


logger = logging.getLogger(__name__)


class RuleBasedScorer:
    """Rule-based job matching scorer.

    Compares a candidate profile against job posting skills and requirements
    to produce component and overall match scores (0-100 each).
    """

    WEIGHTS = {
        "skills_match": 0.50,
        "experience_match": 0.30,
        "education_match": 0.20,
    }

    DEGREE_HIERARCHY = {
        "high_school": 1,
        "associate": 2,
        "bachelor": 3,
        "master": 4,
        "phd": 5,
        "doctorate": 5,
    }

    # Maps experience_level choices to approximate minimum years
    EXPERIENCE_LEVEL_YEARS = {
        "junior": 0,
        "mid": 3,
        "senior": 5,
        "lead": 8,
        "principal": 12,
    }

    def __init__(self, job_posting, profile):
        self.job_posting = job_posting
        self.profile = profile

    def calculate_score(self):
        """Calculate all component scores and the weighted overall score."""
        components = {
            "skills_match": self._skills_match_score(),
            "experience_match": self._experience_match_score(),
            "education_match": self._education_match_score(),
        }
        overall = sum(
            score * self.WEIGHTS[name]
            for name, score in components.items()
        )
        return {
            "overall_score": round(overall, 2),
            "components": components,
        }

    def _skills_match_score(self):
        """Calculate percentage of required job skills found in profile.

        Uses JobSkill (is_required=True) entries on the posting and compares
        against ProfileSkill entries on the candidate profile.
        """
        required_skill_ids = set(
            self.job_posting.job_skills
            .filter(is_required=True)
            .values_list("skill_id", flat=True)
        )

        if not required_skill_ids:
            return 100.0

        profile_skill_ids = set(
            self.profile.skills.values_list("skill_id", flat=True)
        )

        matched = required_skill_ids & profile_skill_ids
        return round((len(matched) / len(required_skill_ids)) * 100, 2)

    def _experience_match_score(self):
        """Compare years of experience against job posting experience level.

        Maps the posting's experience_level choice to approximate minimum
        years and compares against the profile's years_of_experience.
        """
        level = (self.job_posting.experience_level or "").lower().strip()
        if not level:
            return 100.0

        required_years = self.EXPERIENCE_LEVEL_YEARS.get(level)
        if required_years is None or required_years == 0:
            return 100.0

        actual_years = float(self.profile.years_of_experience or 0)

        if actual_years >= required_years:
            return 100.0

        return round((actual_years / required_years) * 100, 2)

    def _education_match_score(self):
        """Compare education level against job requirements.

        Scans the profile education records for degree-level keywords and
        compares the highest found level against the job's must_have
        requirements that mention education-related terms.
        """
        required_rank = self._extract_required_education_rank()
        if required_rank == 0:
            return 100.0

        highest_rank = self._get_highest_education_rank()

        if highest_rank >= required_rank:
            return 100.0
        if highest_rank == 0:
            return 0.0

        return round((highest_rank / required_rank) * 100, 2)

    def _extract_required_education_rank(self):
        """Parse job requirements for education-level keywords."""
        must_have_requirements = self.job_posting.requirements.filter(
            category="must_have",
        )
        highest = 0
        for req in must_have_requirements:
            text = req.requirement_text.lower()
            for keyword, rank in self.DEGREE_HIERARCHY.items():
                if keyword in text:
                    highest = max(highest, rank)
        return highest

    def _get_highest_education_rank(self):
        """Determine the highest degree rank from the profile."""
        highest = 0
        for edu in self.profile.education.all():
            degree_lower = edu.degree_name.lower()
            for keyword, rank in self.DEGREE_HIERARCHY.items():
                if keyword in degree_lower:
                    highest = max(highest, rank)
                    break
        return highest
