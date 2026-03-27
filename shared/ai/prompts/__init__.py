from shared.ai.prompts.base import render_template
from shared.ai.prompts.cover_letter import (
    COVER_LETTER_SCHEMA,
    COVER_LETTER_SYSTEM,
    build_cover_letter_prompt,
)
from shared.ai.prompts.job_parsing import (
    JOB_PARSING_SCHEMA,
    JOB_PARSING_SYSTEM,
    build_job_parsing_prompt,
)
from shared.ai.prompts.matching import (
    SEMANTIC_SCORING_SCHEMA,
    SEMANTIC_SCORING_SYSTEM,
    build_semantic_scoring_prompt,
)
from shared.ai.prompts.resume_tailoring import (
    RESUME_TAILORING_SCHEMA,
    RESUME_TAILORING_SYSTEM,
    build_resume_tailoring_prompt,
)
from shared.ai.prompts.skill_extraction import (
    SKILL_EXTRACTION_SCHEMA,
    SKILL_EXTRACTION_SYSTEM,
    build_skill_extraction_prompt,
)

__all__ = [
    "COVER_LETTER_SCHEMA",
    "COVER_LETTER_SYSTEM",
    "JOB_PARSING_SCHEMA",
    "JOB_PARSING_SYSTEM",
    "RESUME_TAILORING_SCHEMA",
    "RESUME_TAILORING_SYSTEM",
    "SEMANTIC_SCORING_SCHEMA",
    "SEMANTIC_SCORING_SYSTEM",
    "SKILL_EXTRACTION_SCHEMA",
    "SKILL_EXTRACTION_SYSTEM",
    "build_cover_letter_prompt",
    "build_job_parsing_prompt",
    "build_resume_tailoring_prompt",
    "build_semantic_scoring_prompt",
    "build_skill_extraction_prompt",
    "render_template",
]
