"""Validate LLM structured output against expected schemas."""

import logging

logger = logging.getLogger(__name__)


def validate_llm_output(data: dict, schema: dict) -> list[str]:
    """Validate that *data* has the required keys defined by *schema*.

    This is a lightweight validator — it checks for required keys and basic
    type expectations (array/object/string) but does not perform full
    JSON-Schema validation (which would require an additional dependency).

    Args:
        data: The parsed LLM output dict.
        schema: The JSON schema dict (must have a ``properties`` key).

    Returns:
        A list of human-readable error strings. Empty list means valid.
    """
    errors: list[str] = []

    required = schema.get("required", [])
    properties = schema.get("properties", {})

    for key in required:
        if key not in data:
            errors.append(f"Missing required field: '{key}'")
            continue

        value = data[key]
        prop_schema = properties.get(key, {})
        expected_type = prop_schema.get("type")

        if expected_type is None:
            continue

        # Normalise type to a list for union types (e.g. ["string", "null"])
        types = expected_type if isinstance(expected_type, list) else [expected_type]

        if not _type_matches(value, types):
            errors.append(f"Field '{key}' has type {type(value).__name__}, expected one of {types}")

    return errors


def _type_matches(value: object, types: list[str]) -> bool:
    """Check whether *value* matches any of the JSON schema *types*."""
    if value is None:
        return "null" in types

    type_map: dict[str, type | tuple[type, ...]] = {
        "string": str,
        "integer": int,
        "number": (int, float),
        "boolean": bool,
        "array": list,
        "object": dict,
    }

    for t in types:
        expected = type_map.get(t)
        if expected is not None and isinstance(value, expected):
            return True
    return False
