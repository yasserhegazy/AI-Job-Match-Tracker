import hashlib
import uuid
from pathlib import Path

from django.conf import settings
from django.core.files.uploadedfile import UploadedFile


def save_uploaded_file(file: UploadedFile, subdirectory: str, owner_id: str) -> dict:
    """Save an uploaded file to MEDIA_ROOT/{subdirectory}/{owner_id}/{uuid}.{ext}."""
    ext = Path(file.name).suffix.lower()
    unique_name = f"{uuid.uuid4().hex}{ext}"
    relative_dir = Path(subdirectory) / str(owner_id)
    absolute_dir = Path(settings.MEDIA_ROOT) / relative_dir
    absolute_dir.mkdir(parents=True, exist_ok=True)

    file_path = absolute_dir / unique_name
    checksum = hashlib.sha256()

    with open(file_path, "wb") as dest:
        for chunk in file.chunks():
            dest.write(chunk)
            checksum.update(chunk)

    return {
        "file_path": str(relative_dir / unique_name),
        "file_name": file.name,
        "file_size_bytes": file.size,
        "file_type": ext.lstrip("."),
        "checksum": checksum.hexdigest(),
    }


def delete_file(file_path: str) -> bool:
    """Delete a file from MEDIA_ROOT. Returns True if deleted."""
    absolute_path = Path(settings.MEDIA_ROOT) / file_path
    if absolute_path.exists():
        absolute_path.unlink()
        return True
    return False


def get_file_url(file_path: str) -> str:
    """Return the URL for a stored file."""
    return f"/{settings.MEDIA_URL}{file_path}"
