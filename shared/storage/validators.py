from django.conf import settings
from rest_framework.exceptions import ValidationError

ALLOWED_RESUME_EXTENSIONS = {"pdf", "docx"}
ALLOWED_RESUME_MIME_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
MAX_RESUME_SIZE_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_RESUMES_PER_USER = 10


def validate_file_type(file) -> None:
    """Validate that the uploaded file is a supported resume format."""
    ext = file.name.rsplit(".", 1)[-1].lower() if "." in file.name else ""
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise ValidationError(
            {"file": f"Unsupported file type '.{ext}'. Allowed: PDF, DOCX."}
        )
    content_type = getattr(file, "content_type", "")
    if content_type and content_type not in ALLOWED_RESUME_MIME_TYPES:
        raise ValidationError(
            {"file": f"Invalid content type '{content_type}'. Allowed: PDF, DOCX."}
        )


def validate_file_size(file) -> None:
    """Validate that the uploaded file does not exceed the size limit."""
    if file.size > MAX_RESUME_SIZE_BYTES:
        max_mb = MAX_RESUME_SIZE_BYTES // (1024 * 1024)
        raise ValidationError(
            {"file": f"File size exceeds {max_mb}MB limit."}
        )
