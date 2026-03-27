"""Prompts for resume tailoring to a specific job."""

import json

from shared.ai.prompts.base import build_messages

RESUME_TAILORING_SYSTEM = """\
You are an expert resume writer and career coach. Given a candidate's base \
resume data, target job requirements, and a match analysis, produce tailored \
resume sections optimized for the specific role.

Rules:
- Preserve factual accuracy — never fabricate experience or skills.
- Reorder and emphasize skills/experience that match the job requirements.
- Rewrite the professional summary to target this specific role.
- Adjust experience bullet points to highlight relevant accomplishments.
- For each section, explain what was changed and why.
- Use action verbs and quantify achievements where the data supports it.
"""

RESUME_TAILORING_SCHEMA: dict = {
    "title": "resume_tailoring_response",
    "type": "object",
    "properties": {
        "summary": {
            "type": "object",
            "properties": {
                "original": {"type": ["string", "null"]},
                "tailored": {"type": "string"},
                "changes": {"type": "string", "description": "What was changed and why"},
            },
            "required": ["original", "tailored", "changes"],
            "additionalProperties": False,
        },
        "experience": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "company": {"type": "string"},
                    "role": {"type": "string"},
                    "originalBullets": {"type": "array", "items": {"type": "string"}},
                    "tailoredBullets": {"type": "array", "items": {"type": "string"}},
                    "changes": {"type": "string"},
                },
                "required": ["company", "role", "originalBullets", "tailoredBullets", "changes"],
                "additionalProperties": False,
            },
        },
        "skills": {
            "type": "object",
            "properties": {
                "original": {"type": "array", "items": {"type": "string"}},
                "tailored": {"type": "array", "items": {"type": "string"}},
                "changes": {"type": "string"},
            },
            "required": ["original", "tailored", "changes"],
            "additionalProperties": False,
        },
        "additionalSuggestions": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Extra tips for the candidate",
        },
    },
    "required": ["summary", "experience", "skills", "additionalSuggestions"],
    "additionalProperties": False,
}


def build_resume_tailoring_prompt(
    *,
    resume_data: dict,
    job_requirements: dict,
    match_analysis: dict | None = None,
) -> list[dict]:
    """Build messages for resume tailoring.

    Args:
        resume_data: Candidate's base resume (sections, bullets, skills).
        job_requirements: Parsed job requirements dict.
        match_analysis: Optional prior match analysis for context.

    Returns:
        List of message dicts for the LLM.
    """
    parts = [
        "Tailor the following resume for the target job.\n",
        f"## Base Resume\n```json\n{json.dumps(resume_data, indent=2)}\n```\n",
        f"## Job Requirements\n```json\n{json.dumps(job_requirements, indent=2)}\n```\n",
    ]
    if match_analysis:
        parts.append(f"## Match Analysis\n```json\n{json.dumps(match_analysis, indent=2)}\n```\n")

    return build_messages(system=RESUME_TAILORING_SYSTEM, user="\n".join(parts))
