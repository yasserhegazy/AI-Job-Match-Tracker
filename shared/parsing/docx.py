import logging

from docx import Document
from docx.opc.exceptions import PackageNotFoundError

logger = logging.getLogger(__name__)


def extract_text_from_docx(file_path: str) -> str:
    """Extract text content from a DOCX file using python-docx.

    Extracts text from paragraphs and tables, preserving logical order.
    Raises ValueError if the file cannot be read or contains no text.
    """
    try:
        doc = Document(file_path)
        parts = []

        for paragraph in doc.paragraphs:
            text = paragraph.text.strip()
            if text:
                parts.append(text)

        # Also extract text from tables
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells if cell.text.strip()
                )
                if row_text:
                    parts.append(row_text)

        if not parts:
            raise ValueError("No extractable text found in DOCX file.")

        return "\n".join(parts)

    except PackageNotFoundError as exc:
        logger.error("Failed to open DOCX %s: %s", file_path, exc)
        raise ValueError(f"Invalid or corrupted DOCX file: {exc}") from exc
    except Exception as exc:
        if isinstance(exc, ValueError):
            raise
        logger.error("Unexpected error reading DOCX %s: %s", file_path, exc)
        raise ValueError(f"Failed to read DOCX file: {exc}") from exc
