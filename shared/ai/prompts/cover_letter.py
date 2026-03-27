"""Prompts for cover letter generation."""

import json

from shared.ai.prompts.base import build_messages

VALID_TONES = ("professional", "enthusiastic", "technical", "conversational")

COVER_LETTER_SYSTEM = """\
You are an expert cover letter writer. Given a candidate's profile, a target \
job posting, and optional match analysis, write a compelling, personalized \
cover letter.

Structure:
1. Opening — hook mentioning the specific role and company.
2. Relevant Experience — 1-2 paragraphs connecting past experience to the role.
3. Company Fit — why this company/team excites the candidate.
4. Call to Action — confident closing inviting further conversation.

Rules:
- Match the requested tone exactly.
- Keep the letter concise (250-400 words).
- Never fabricate facts; only use information provided.
- Reference specific job requirements and how the candidate meets them.
"""

COVER_LETTER_SCHEMA: dict = {
    "title": "cover_letter_response",
    "type": "object",
    "properties": {
        "opening": {"type": "string"},
        "relevantExperience": {"type": "string"},
        "companyFit": {"type": "string"},
        "callToAction": {"type": "string"},
        "fullText": {"type": "string", "description": "Complete cover letter as plain text"},
        "htmlFormatted": {"type": "string", "description": "HTML-formatted version"},
        "tone": {"type": "string", "enum": list(VALID_TONES)},
        "wordCount": {"type": "integer"},
    },
    "required": [
        "opening",
        "relevantExperience",
        "companyFit",
        "callToAction",
        "fullText",
        "htmlFormatted",
        "tone",
        "wordCount",
    ],
    "additionalProperties": False,
}


def build_cover_letter_prompt(
    *,
    candidate_profile: dict,
    job_info: dict,
    tone: str = "professional",
    match_analysis: dict | None = None,
) -> list[dict]:
    """Build messages for cover letter generation.

    Args:
        candidate_profile: Dict with candidate's background.
        job_info: Dict with job title, company, requirements, etc.
        tone: Desired letter tone (professional, enthusiastic, technical, conversational).
        match_analysis: Optional match analysis for personalization.

    Returns:
        List of message dicts for the LLM.

    Raises:
        ValueError: If *tone* is not a supported option.
    """
    if tone not in VALID_TONES:
        raise ValueError(f"Invalid tone '{tone}'. Must be one of: {', '.join(VALID_TONES)}")

    parts = [
        f"Write a cover letter in a **{tone}** tone.\n",
        f"## Candidate Profile\n```json\n{json.dumps(candidate_profile, indent=2)}\n```\n",
        f"## Job Information\n```json\n{json.dumps(job_info, indent=2)}\n```\n",
    ]
    if match_analysis:
        parts.append(f"## Match Analysis\n```json\n{json.dumps(match_analysis, indent=2)}\n```\n")

    return build_messages(system=COVER_LETTER_SYSTEM, user="\n".join(parts))
