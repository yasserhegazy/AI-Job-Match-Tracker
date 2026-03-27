import re
import unicodedata


def clean_extracted_text(raw_text: str) -> str:
    """Clean and normalize raw text extracted from a resume file.

    Handles:
    - Unicode normalization (NFKD → composed forms, smart quotes → ASCII)
    - Excess whitespace and blank lines
    - Control characters
    - Common OCR/extraction artifacts
    """
    if not raw_text:
        return ""

    text = raw_text

    # Normalize Unicode (NFKC keeps composed forms, normalizes ligatures)
    text = unicodedata.normalize("NFKC", text)

    # Replace common smart quotes and dashes with ASCII equivalents
    replacements = {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "--",
        "\u2026": "...",
        "\u00a0": " ",  # non-breaking space
        "\u200b": "",   # zero-width space
        "\ufeff": "",   # BOM
    }
    for char, replacement in replacements.items():
        text = text.replace(char, replacement)

    # Remove control characters (keep newlines and tabs)
    text = re.sub(r"[^\S\n\t]+", " ", text)

    # Collapse multiple blank lines into at most two newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Strip trailing whitespace on each line
    text = "\n".join(line.rstrip() for line in text.split("\n"))

    # Strip leading/trailing whitespace from the whole text
    text = text.strip()

    return text
