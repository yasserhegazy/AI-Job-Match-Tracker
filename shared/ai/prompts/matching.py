"""Prompts for semantic match scoring between candidates and jobs."""

import json

from shared.ai.prompts.base import build_messages

SEMANTIC_SCORING_SYSTEM = """\
You are an expert recruiter and hiring-match analyst. Given a candidate profile \
(skills, experience, education, projects) and a set of job requirements, produce \
a detailed match analysis.

Scoring guidelines:
- Overall score is 0–100, where 100 = perfect match.
- Component scores cover: skills_match, experience_match, education_match, \
  project_relevance.
- Each component score is 0–100.
- Provide concrete evidence items linking profile elements to job requirements.
- List clear strengths (what the candidate excels at for this role).
- List clear gaps (what the candidate lacks).
- Be objective and base scores solely on the provided data.
"""

SEMANTIC_SCORING_SCHEMA: dict = {
    "title": "semantic_scoring_response",
    "type": "object",
    "properties": {
        "overallScore": {
            "type": "integer",
            "minimum": 0,
            "maximum": 100,
            "description": "Overall match score",
        },
        "componentScores": {
            "type": "object",
            "properties": {
                "skillsMatch": {"type": "integer", "minimum": 0, "maximum": 100},
                "experienceMatch": {"type": "integer", "minimum": 0, "maximum": 100},
                "educationMatch": {"type": "integer", "minimum": 0, "maximum": 100},
                "projectRelevance": {"type": "integer", "minimum": 0, "maximum": 100},
            },
            "required": ["skillsMatch", "experienceMatch", "educationMatch", "projectRelevance"],
            "additionalProperties": False,
        },
        "evidence": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "profileItem": {"type": "string"},
                    "jobRequirement": {"type": "string"},
                    "relevance": {"type": "string", "enum": ["strong", "moderate", "weak"]},
                },
                "required": ["profileItem", "jobRequirement", "relevance"],
                "additionalProperties": False,
            },
        },
        "strengths": {"type": "array", "items": {"type": "string"}},
        "gaps": {"type": "array", "items": {"type": "string"}},
        "summary": {"type": "string", "description": "Brief narrative summary"},
    },
    "required": ["overallScore", "componentScores", "evidence", "strengths", "gaps", "summary"],
    "additionalProperties": False,
}


def build_semantic_scoring_prompt(*, candidate_profile: dict, job_requirements: dict) -> list[dict]:
    """Build messages for semantic match scoring.

    Args:
        candidate_profile: Dict containing skills, experience, education, projects.
        job_requirements: Dict containing the parsed job requirements.

    Returns:
        List of message dicts for the LLM.
    """
    user_content = (
        "Evaluate how well this candidate matches the job.\n\n"
        f"## Candidate Profile\n```json\n{json.dumps(candidate_profile, indent=2)}\n```\n\n"
        f"## Job Requirements\n```json\n{json.dumps(job_requirements, indent=2)}\n```"
    )
    return build_messages(system=SEMANTIC_SCORING_SYSTEM, user=user_content)
