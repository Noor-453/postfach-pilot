"""API endpoints for letters (Briefe) and their uploaded files."""

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Case, Letter
from app.schemas import LetterCreate, LetterRead, LetterUpdate
from app.storage import delete_file, get_media_type, get_upload_dir, save_upload

router = APIRouter(prefix="/api/letters", tags=["Letters"])


def get_letter_or_404(letter_id: int, db: Session) -> Letter:
    """Load a letter, or stop the request with a 404 error."""
    letter = db.get(Letter, letter_id)
    if letter is None:
        raise HTTPException(status_code=404, detail="Letter not found")
    return letter


def ensure_case_exists(case_id: int, db: Session) -> None:
    """Stop the request with a 404 error if the case doesn't exist."""
    if db.get(Case, case_id) is None:
        raise HTTPException(status_code=404, detail="Case not found")


@router.post("", response_model=LetterRead, status_code=201)
def create_letter(data: LetterCreate, db: Session = Depends(get_db)) -> Letter:
    """Add a letter to an existing case."""
    ensure_case_exists(data.case_id, db)

    letter = Letter(**data.model_dump())
    db.add(letter)
    db.commit()
    db.refresh(letter)
    return letter


@router.get("/{letter_id}", response_model=LetterRead)
def get_letter(letter_id: int, db: Session = Depends(get_db)) -> Letter:
    """Return one letter."""
    return get_letter_or_404(letter_id, db)


@router.patch("/{letter_id}", response_model=LetterRead)
def update_letter(
    letter_id: int, data: LetterUpdate, db: Session = Depends(get_db)
) -> Letter:
    """Correct a letter's details or move it to another case."""
    letter = get_letter_or_404(letter_id, db)
    changes = data.model_dump(exclude_unset=True)

    if "case_id" in changes:
        ensure_case_exists(changes["case_id"], db)

    for field, value in changes.items():
        setattr(letter, field, value)

    db.commit()
    db.refresh(letter)
    return letter


@router.delete("/{letter_id}", status_code=204)
def delete_letter(letter_id: int, db: Session = Depends(get_db)) -> None:
    """Delete a letter and its uploaded file."""
    letter = get_letter_or_404(letter_id, db)
    file_name = letter.file_path

    db.delete(letter)
    db.commit()

    # The file goes last, so a database error can't leave a letter without its file.
    delete_file(file_name)


@router.post("/{letter_id}/file", response_model=LetterRead)
def upload_letter_file(
    letter_id: int, file: UploadFile, db: Session = Depends(get_db)
) -> Letter:
    """Save a photo or PDF for a letter, replacing any earlier file."""
    letter = get_letter_or_404(letter_id, db)
    old_file_name = letter.file_path

    letter.file_path = save_upload(file)
    db.commit()
    db.refresh(letter)

    delete_file(old_file_name)
    return letter


@router.get("/{letter_id}/file")
def download_letter_file(
    letter_id: int, db: Session = Depends(get_db)
) -> FileResponse:
    """Return a letter's uploaded file."""
    letter = get_letter_or_404(letter_id, db)
    if letter.file_path is None:
        raise HTTPException(status_code=404, detail="Letter has no file")

    path = get_upload_dir() / letter.file_path
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(path, media_type=get_media_type(letter.file_path))