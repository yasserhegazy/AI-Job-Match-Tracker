import logging

import pdfplumber
from pdfminer.pdfparser import PDFSyntaxError

logger = logging.getLogger(__name__)


def extract_text_from_pdf(file_path: str) -> str:
    """Extract text content from a PDF file using pdfplumber.

    Returns the concatenated text of all pages separated by newlines.
    Raises ValueError if the file cannot be read or contains no extractable text.
    """
    try:
        pages_text = []
        with pdfplumber.open(file_path) as pdf:
            for page in pdf.pages:
                text = page.extract_text()
                if text:
                    pages_text.append(text)

        if not pages_text:
            raise ValueError(
                "No extractable text found in PDF. "
                "The file may be scanned/image-based."
            )

        return "\n\n".join(pages_text)

    except PDFSyntaxError as exc:
        logger.error("Failed to parse PDF %s: %s", file_path, exc)
        raise ValueError(f"Invalid or corrupted PDF file: {exc}") from exc
    except Exception as exc:
        if isinstance(exc, ValueError):
            raise
        logger.error("Unexpected error reading PDF %s: %s", file_path, exc)
        raise ValueError(f"Failed to read PDF file: {exc}") from exc
