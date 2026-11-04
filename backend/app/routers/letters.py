"""API endpoints for letters (Briefe)."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Case, Letter
from app.schemas import LetterCreate, LetterRead, LetterUpdate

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
    """Delete a letter."""
    db.delete(get_letter_or_404(letter_id, db))
    db.commit()