"""Base prompt template utilities."""

import string


def render_template(template: str, **kwargs: str) -> str:
    """Render a prompt template with safe string substitution.

    Uses ``string.Template`` so that only ``$variable`` / ``${variable}``
    placeholders are expanded – stray ``%`` or ``{}`` in the prompt text
    won't cause errors.

    Args:
        template: Template string with ``$variable`` placeholders.
        **kwargs: Variable names and their values.

    Returns:
        The rendered string.
    """
    return string.Template(template).safe_substitute(**kwargs)


def build_messages(*, system: str, user: str) -> list[dict]:
    """Build a standard system + user message list.

    Args:
        system: System message content.
        user: User message content.

    Returns:
        List of message dicts ready for an LLM provider.
    """
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ]
