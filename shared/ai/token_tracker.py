import logging
from typing import Any

from shared.ai.config import TASK_MODEL_MAP

logger = logging.getLogger(__name__)


def estimate_cost(*, model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimate the dollar cost of an LLM call.

    Looks up pricing from TASK_MODEL_MAP by model name. Returns 0.0 if the
    model is not found in the pricing table.

    Args:
        model: The model name (e.g. "gpt-4o").
        prompt_tokens: Number of input tokens.
        completion_tokens: Number of output tokens.

    Returns:
        Estimated cost in USD.
    """
    pricing = _get_pricing(model)
    if pricing is None:
        logger.warning("No pricing data for model '%s'; cost estimate will be 0.0", model)
        return 0.0

    input_cost = (prompt_tokens / 1000) * pricing["cost_per_1k_input"]
    output_cost = (completion_tokens / 1000) * pricing["cost_per_1k_output"]
    return round(input_cost + output_cost, 6)


def log_usage(
    *,
    user_id: int | str,
    task_type: str,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
) -> dict[str, Any]:
    """Log token usage and estimated cost for an LLM call.

    Args:
        user_id: ID of the user who initiated the request.
        task_type: The AI task type (e.g. "job_parsing").
        model: Model identifier used.
        prompt_tokens: Number of input tokens.
        completion_tokens: Number of output tokens.

    Returns:
        A dict summarizing the usage record.
    """
    total_tokens = prompt_tokens + completion_tokens
    cost = estimate_cost(model=model, prompt_tokens=prompt_tokens, completion_tokens=completion_tokens)

    record = {
        "user_id": user_id,
        "task_type": task_type,
        "model": model,
        "prompt_tokens": prompt_tokens,
        "completion_tokens": completion_tokens,
        "total_tokens": total_tokens,
        "estimated_cost_usd": cost,
    }

    logger.info(
        "LLM usage | user=%s task=%s model=%s tokens=%d (in=%d out=%d) cost=$%.6f",
        user_id,
        task_type,
        model,
        total_tokens,
        prompt_tokens,
        completion_tokens,
        cost,
    )
    return record


def _get_pricing(model: str) -> dict[str, float] | None:
    """Look up input/output pricing for a model from TASK_MODEL_MAP."""
    for cfg in TASK_MODEL_MAP.values():
        if cfg.model_name == model:
            return {
                "cost_per_1k_input": cfg.cost_per_1k_input,
                "cost_per_1k_output": cfg.cost_per_1k_output,
            }
    return None
