"""Checking, saving and deleting uploaded letter files."""

import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

MAX_FILE_SIZE = 15 * 1024 * 1024  # 15 MB, the limit shown in the design
CHUNK_SIZE = 1024 * 1024  # Read files 1 MB at a time

# Each file type starts with the same bytes, whatever the file is called.
FILE_SIGNATURES = {
    b"%PDF-": ".pdf",
    b"\xff\xd8\xff": ".jpg",
    b"\x89PNG\r\n\x1a\n": ".png",
}

MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".jpg": "image/jpeg",
    ".png": "image/png",
}


def get_upload_dir() -> Path:
    """Return the folder for uploads, which is set in compose.yml."""
    return Path(os.environ["UPLOAD_DIR"])


def detect_extension(header: bytes) -> str | None:
    """Find the file type from the file's first bytes."""
    for signature, extension in FILE_SIGNATURES.items():
        if header.startswith(signature):
            return extension
    return None


def save_upload(upload: UploadFile) -> str:
    """Check an uploaded file, save it and return its stored name."""
    extension = detect_extension(upload.file.read(16))
    if extension is None:
        raise HTTPException(
            status_code=415, detail="Only PDF, JPEG and PNG files are allowed"
        )

    upload_dir = get_upload_dir()
    upload_dir.mkdir(parents=True, exist_ok=True)

    # A random name means a user's filename can't overwrite or reach other files.
    file_name = f"{uuid.uuid4().hex}{extension}"
    target = upload_dir / file_name

    # Go back to the start, because the check above already read the first bytes.
    upload.file.seek(0)
    size = 0

    try:
        with target.open("wb") as output:
            while chunk := upload.file.read(CHUNK_SIZE):
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    raise HTTPException(
                        status_code=413, detail="File is larger than 15 MB"
                    )
                output.write(chunk)
    except Exception:
        # Never leave a half-written file behind.
        target.unlink(missing_ok=True)
        raise

    return file_name


def delete_file(file_name: str | None) -> None:
    """Delete a stored file, if there is one."""
    if file_name:
        (get_upload_dir() / file_name).unlink(missing_ok=True)


def get_media_type(file_name: str) -> str:
    """Return the type that tells the browser how to display a file."""
    return MEDIA_TYPES[Path(file_name).suffix]