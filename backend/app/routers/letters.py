"""API endpoints for letters (Briefe) and their uploaded files.

Every endpoint only sees letters in the user's own cases (NF1).
"""

from fastapi import APIRouter, Depends, HTTPException, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.case_matching import LetterAnalysisResponse, add_case_info
from app.database import get_db
from app.letter_analysis import LetterFileError, analyze_letter
from app.llm import LLMError
from app.models import Case, Letter, User
from app.schemas import LetterCreate, LetterRead, LetterUpdate
from app.storage import (
    MAX_FILE_SIZE,
    delete_file,
    detect_extension,
    get_media_type,
    get_upload_dir,
    save_upload,
)

router = APIRouter(prefix="/api/letters", tags=["Letters"])


def get_letter_or_404(letter_id: int, db: Session, user: User) -> Letter:
    """Load a letter from one of the user's cases, or stop the request with 404."""
    letter = db.get(Letter, letter_id)
    if letter is None or letter.case.user_id != user.id:
        raise HTTPException(status_code=404, detail="Letter not found")
    return letter


def ensure_case_exists(case_id: int, db: Session, user: User) -> None:
    """Stop the request with 404 if the case doesn't exist or belongs to someone else."""
    case = db.get(Case, case_id)
    if case is None or case.user_id != user.id:
        raise HTTPException(status_code=404, detail="Case not found")


@router.post("", response_model=LetterRead, status_code=201)
def create_letter(
    data: LetterCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Letter:
    """Add a letter to one of the user's cases."""
    ensure_case_exists(data.case_id, db, user)

    letter = Letter(**data.model_dump())
    db.add(letter)
    db.commit()
    db.refresh(letter)
    return letter


@router.post("/analyze", response_model=LetterAnalysisResponse)
def analyze_letter_file(
    file: UploadFile,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> LetterAnalysisResponse:
    """Read a photo or PDF with the language model and return the recognized details.

    Also suggests the case the letter belongs to (F7) and warns if it is
    probably already saved. Nothing is saved here: the user checks and
    corrects the result first (F5, NF2).
    """
    data = file.file.read(MAX_FILE_SIZE + 1)
    if not data:
        raise HTTPException(status_code=400, detail="The file is empty")
    if len(data) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="File is larger than 15 MB")

    extension = detect_extension(data[:16])
    if extension is None:
        raise HTTPException(
            status_code=415, detail="Only PDF, JPEG and PNG files are allowed"
        )

    try:
        result = analyze_letter(data, extension)
    except LetterFileError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc

    # F3: private or unsuitable documents are rejected (and never saved, NF2).
    if not result.is_official_letter:
        raise HTTPException(
            status_code=422, detail="This does not look like an official letter"
        )

    # F7: suggest an existing case, and warn if the letter is probably saved already
    return add_case_info(db, result, user.id)


@router.get("/{letter_id}", response_model=LetterRead)
def get_letter(
    letter_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Letter:
    """Return one letter."""
    return get_letter_or_404(letter_id, db, user)


@router.patch("/{letter_id}", response_model=LetterRead)
def update_letter(
    letter_id: int,
    data: LetterUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Letter:
    """Correct a letter's details or move it to another case."""
    letter = get_letter_or_404(letter_id, db, user)
    changes = data.model_dump(exclude_unset=True)

    if "case_id" in changes:
        ensure_case_exists(changes["case_id"], db, user)

    for field, value in changes.items():
        setattr(letter, field, value)

    db.commit()
    db.refresh(letter)
    return letter


@router.delete("/{letter_id}", status_code=204)
def delete_letter(
    letter_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    """Delete a letter and its uploaded file."""
    letter = get_letter_or_404(letter_id, db, user)
    file_name = letter.file_path

    db.delete(letter)
    db.commit()

    # The file goes last, so a database error can't leave a letter without its file.
    delete_file(file_name)


@router.post("/{letter_id}/file", response_model=LetterRead)
def upload_letter_file(
    letter_id: int,
    file: UploadFile,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> Letter:
    """Save a photo or PDF for a letter, replacing any earlier file."""
    letter = get_letter_or_404(letter_id, db, user)
    old_file_name = letter.file_path

    letter.file_path = save_upload(file)
    db.commit()
    db.refresh(letter)

    delete_file(old_file_name)
    return letter


@router.get("/{letter_id}/file")
def download_letter_file(
    letter_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> FileResponse:
    """Return a letter's uploaded file."""
    letter = get_letter_or_404(letter_id, db, user)
    if letter.file_path is None:
        raise HTTPException(status_code=404, detail="Letter has no file")

    path = get_upload_dir() / letter.file_path
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found")

    return FileResponse(path, media_type=get_media_type(letter.file_path))