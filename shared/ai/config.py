from dataclasses import dataclass


@dataclass(frozen=True)
class ModelConfig:
    """Configuration for a specific model used by a task."""

    model_name: str
    temperature: float
    max_tokens: int
    cost_per_1k_input: float
    cost_per_1k_output: float


TASK_MODEL_MAP: dict[str, ModelConfig] = {
    "job_parsing": ModelConfig("gpt-4o-mini", 0.2, 4096, 0.00015, 0.0006),
    "semantic_scoring": ModelConfig("gpt-4o", 0.3, 4096, 0.005, 0.015),
    "resume_tailoring": ModelConfig("gpt-4o", 0.4, 8192, 0.005, 0.015),
    "cover_letter": ModelConfig("gpt-4o", 0.5, 4096, 0.005, 0.015),
    "skill_extraction": ModelConfig("gpt-4o-mini", 0.2, 2048, 0.00015, 0.0006),
}


def get_model_config(task_type: str) -> ModelConfig:
    """Return the ModelConfig for the given task type.

    Args:
        task_type: One of the keys in TASK_MODEL_MAP.

    Raises:
        ValueError: If task_type is not recognized.
    """
    if task_type not in TASK_MODEL_MAP:
        raise ValueError(f"Unknown task type: {task_type}. Valid types: {', '.join(TASK_MODEL_MAP)}")
    return TASK_MODEL_MAP[task_type]
