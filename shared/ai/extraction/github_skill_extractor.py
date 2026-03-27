"""Extract developer skills from GitHub repository metadata."""

import logging

from django.conf import settings

from shared.ai.base import BaseLLMProvider
from shared.ai.cache import get_cached_response, set_cached_response
from shared.ai.config import get_model_config
from shared.ai.prompts.skill_extraction import SKILL_EXTRACTION_SCHEMA, build_skill_extraction_prompt
from shared.ai.retry import with_retry
from shared.ai.token_tracker import log_usage

logger = logging.getLogger(__name__)

# Rule-based language → skill mapping applied before the LLM call.
_LANGUAGE_SKILL_MAP: dict[str, str] = {
    "Python": "Python",
    "JavaScript": "JavaScript",
    "TypeScript": "TypeScript",
    "Java": "Java",
    "Go": "Go",
    "Rust": "Rust",
    "C++": "C++",
    "C#": "C#",
    "Ruby": "Ruby",
    "PHP": "PHP",
    "Swift": "Swift",
    "Kotlin": "Kotlin",
    "Shell": "Bash/Shell",
    "HTML": "HTML",
    "CSS": "CSS",
    "Dart": "Dart",
    "Scala": "Scala",
    "R": "R",
}

_TOPIC_SKILL_MAP: dict[str, str] = {
    "react": "React",
    "reactjs": "React",
    "django": "Django",
    "flask": "Flask",
    "fastapi": "FastAPI",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "machine-learning": "Machine Learning",
    "deep-learning": "Deep Learning",
    "tensorflow": "TensorFlow",
    "pytorch": "PyTorch",
    "aws": "AWS",
    "graphql": "GraphQL",
    "nextjs": "Next.js",
    "vue": "Vue.js",
    "angular": "Angular",
    "postgresql": "PostgreSQL",
    "mongodb": "MongoDB",
    "redis": "Redis",
    "celery": "Celery",
}


class GitHubSkillExtractor:
    """Extract skills from GitHub repository metadata.

    Applies rule-based extraction first (language & topic mapping), then
    uses an LLM for deeper inference from descriptions and context.
    """

    TASK_TYPE = "skill_extraction"

    def __init__(self, provider: BaseLLMProvider) -> None:
        self._provider = provider
        self._config = get_model_config(self.TASK_TYPE)

    def extract(
        self,
        repos: list[dict],
        *,
        user_id: int | str | None = None,
        force_refresh: bool = False,
    ) -> dict:
        """Extract skills from a list of GitHub repositories.

        Args:
            repos: List of repo dicts with keys: name, description, language, topics.
            user_id: Optional user ID for usage tracking.
            force_refresh: Bypass cache if True.

        Returns:
            Dict with ``skills`` (list of skill objects) and ``summary``.
        """
        # Phase 1: rule-based extraction
        rule_skills = self._rule_based_extract(repos)

        # Phase 2: LLM-based extraction
        messages = build_skill_extraction_prompt(repos)

        if not force_refresh:
            cached = get_cached_response(
                messages=messages,
                model=self._config.model_name,
                temperature=self._config.temperature,
            )
            if cached is not None:
                logger.info("Skill extraction cache hit")
                return cached

        llm_result = with_retry(
            lambda: self._provider.complete_json(
                messages=messages,
                model=self._config.model_name,
                schema=SKILL_EXTRACTION_SCHEMA,
                temperature=self._config.temperature,
            )
        )

        # Merge rule-based skills with LLM skills (LLM takes priority on overlap)
        merged = self._merge_skills(rule_skills, llm_result.get("skills", []))
        llm_result["skills"] = merged

        ttl = getattr(settings, "AI_CACHE_TTL", {}).get(self.TASK_TYPE, 86400)
        set_cached_response(
            messages=messages,
            model=self._config.model_name,
            temperature=self._config.temperature,
            response=llm_result,
            ttl=ttl,
        )

        if user_id is not None:
            log_usage(
                user_id=user_id,
                task_type=self.TASK_TYPE,
                model=self._config.model_name,
                prompt_tokens=0,
                completion_tokens=0,
            )

        return llm_result

    @staticmethod
    def _rule_based_extract(repos: list[dict]) -> list[dict]:
        """Extract skills from languages and topics using deterministic maps."""
        skills: dict[str, dict] = {}

        for repo in repos:
            lang = repo.get("language")
            if lang and lang in _LANGUAGE_SKILL_MAP:
                name = _LANGUAGE_SKILL_MAP[lang]
                entry = skills.setdefault(
                    name,
                    {
                        "name": name,
                        "category": "language",
                        "confidence": 0.0,
                        "evidenceRepos": [],
                    },
                )
                entry["evidenceRepos"].append(repo.get("name", ""))
                entry["confidence"] = min(1.0, entry["confidence"] + 0.3)

            for topic in repo.get("topics", []):
                topic_lower = topic.lower()
                if topic_lower in _TOPIC_SKILL_MAP:
                    name = _TOPIC_SKILL_MAP[topic_lower]
                    entry = skills.setdefault(
                        name,
                        {
                            "name": name,
                            "category": "framework",
                            "confidence": 0.0,
                            "evidenceRepos": [],
                        },
                    )
                    entry["evidenceRepos"].append(repo.get("name", ""))
                    entry["confidence"] = min(1.0, entry["confidence"] + 0.3)

        return list(skills.values())

    @staticmethod
    def _merge_skills(rule_skills: list[dict], llm_skills: list[dict]) -> list[dict]:
        """Merge rule-based and LLM-extracted skills, preferring LLM on overlap."""
        by_name: dict[str, dict] = {}

        for skill in rule_skills:
            by_name[skill["name"].lower()] = skill

        for skill in llm_skills:
            key = skill["name"].lower()
            if key in by_name:
                # Keep higher confidence, merge evidence repos
                existing = by_name[key]
                existing["confidence"] = max(existing["confidence"], skill.get("confidence", 0.0))
                existing_repos = set(existing.get("evidenceRepos", []))
                existing_repos.update(skill.get("evidenceRepos", []))
                existing["evidenceRepos"] = sorted(existing_repos)
                if skill.get("category"):
                    existing["category"] = skill["category"]
            else:
                by_name[key] = skill

        return sorted(by_name.values(), key=lambda s: s.get("confidence", 0), reverse=True)
