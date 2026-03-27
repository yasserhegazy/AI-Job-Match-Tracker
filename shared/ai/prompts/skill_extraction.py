"""Prompts for extracting developer skills from GitHub repository data."""

import json

from shared.ai.prompts.base import build_messages

SKILL_EXTRACTION_SYSTEM = """\
You are an expert developer skills analyst. Given a list of GitHub repositories \
(with name, description, primary language, and topics), extract a comprehensive \
list of technical skills the developer likely possesses.

Rules:
- Assign each skill a confidence score from 0.0 to 1.0.
- Higher confidence for: repos with activity, explicit topic tags, primary languages.
- Lower confidence for: inferred skills (e.g. "likely knows SQL if using Django").
- Group skills into categories: languages, frameworks, tools, concepts.
- Do not hallucinate skills with no supporting evidence.
- Deduplicate skills across repos — aggregate confidence.
"""

SKILL_EXTRACTION_SCHEMA: dict = {
    "title": "skill_extraction_response",
    "type": "object",
    "properties": {
        "skills": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "category": {
                        "type": "string",
                        "enum": ["language", "framework", "tool", "concept"],
                    },
                    "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
                    "evidenceRepos": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Repo names that support this skill",
                    },
                },
                "required": ["name", "category", "confidence", "evidenceRepos"],
                "additionalProperties": False,
            },
        },
        "summary": {"type": "string", "description": "Brief profile summary"},
    },
    "required": ["skills", "summary"],
    "additionalProperties": False,
}


def build_skill_extraction_prompt(repos: list[dict]) -> list[dict]:
    """Build messages for GitHub skill extraction.

    Args:
        repos: List of repo dicts, each having at minimum 'name', 'description',
               'language', and 'topics' keys.

    Returns:
        List of message dicts for the LLM.
    """
    user_content = (
        "Analyze the following GitHub repositories and extract the developer's skills "
        "with confidence scores.\n\n"
        f"## Repositories\n```json\n{json.dumps(repos, indent=2)}\n```"
    )
    return build_messages(system=SKILL_EXTRACTION_SYSTEM, user=user_content)
