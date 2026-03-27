"""Prompts for AI-powered job description parsing."""

from shared.ai.prompts.base import build_messages

JOB_PARSING_SYSTEM = """\
You are a job posting analyzer. Your task is to extract structured information \
from a raw job posting. Return ONLY valid JSON matching the required schema.

Rules:
- Extract all available fields; set missing fields to null.
- For skills, separate required from preferred/nice-to-have.
- Normalize the experience level to one of: entry, mid, senior, lead, principal.
- For salary, extract min/max and currency if stated; otherwise set to null.
- Keep the original wording for responsibilities and requirements.
- Work model must be one of: remote, hybrid, onsite, null.
"""

JOB_PARSING_SCHEMA: dict = {
    "title": "job_parsing_response",
    "type": "object",
    "properties": {
        "title": {"type": ["string", "null"], "description": "Job title"},
        "companyName": {"type": ["string", "null"], "description": "Company name"},
        "location": {"type": ["string", "null"], "description": "Job location"},
        "workModel": {
            "type": ["string", "null"],
            "enum": ["remote", "hybrid", "onsite", None],
            "description": "Work arrangement",
        },
        "experienceLevel": {
            "type": ["string", "null"],
            "enum": ["entry", "mid", "senior", "lead", "principal", None],
            "description": "Required seniority",
        },
        "salary": {
            "type": ["object", "null"],
            "properties": {
                "min": {"type": ["number", "null"]},
                "max": {"type": ["number", "null"]},
                "currency": {"type": ["string", "null"]},
                "period": {"type": ["string", "null"]},
            },
            "additionalProperties": False,
        },
        "requiredSkills": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Skills explicitly required",
        },
        "preferredSkills": {
            "type": "array",
            "items": {"type": "string"},
            "description": "Nice-to-have skills",
        },
        "responsibilities": {
            "type": "array",
            "items": {"type": "string"},
        },
        "requirements": {
            "type": "array",
            "items": {"type": "string"},
        },
        "benefits": {
            "type": "array",
            "items": {"type": "string"},
        },
        "description": {"type": ["string", "null"], "description": "Brief summary of the role"},
    },
    "required": [
        "title",
        "companyName",
        "location",
        "workModel",
        "experienceLevel",
        "salary",
        "requiredSkills",
        "preferredSkills",
        "responsibilities",
        "requirements",
        "benefits",
        "description",
    ],
    "additionalProperties": False,
}


def build_job_parsing_prompt(raw_content: str) -> list[dict]:
    """Build messages for job description parsing.

    Args:
        raw_content: The raw text of a job posting.

    Returns:
        List of message dicts for the LLM.
    """
    return build_messages(
        system=JOB_PARSING_SYSTEM,
        user=f"Parse the following job posting and extract structured data:\n\n{raw_content}",
    )
