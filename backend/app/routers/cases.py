"""API endpoints for cases (Vorgänge). Every endpoint only sees the user's own cases (NF1)."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Case, User
from app.schemas import CaseCreate, CaseDetail, CaseRead, CaseStatus, CaseUpdate
from app.services import sort_by_next_deadline, summarize_case
from app.storage import delete_file

router = APIRouter(prefix="/api/cases", tags=["Cases"])


def get_case_or_404(case_id: int, db: Session, user: User) -> Case:
    """Load one of the user's cases, or stop the request with a 404 error.

    Another user's case also gives 404 (not 403), so nobody can find out
    which case IDs exist.
    """
    case = db.get(Case, case_id)
    if case is None or case.user_id != user.id:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


def build_case_detail(case: Case) -> dict[str, Any]:
    """Combine a case's summary with its letters."""
    return {**summarize_case(case), "letters": case.letters}


@router.get("", response_model=list[CaseRead])
def list_cases(
    status: CaseStatus | None = None,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> list[dict[str, Any]]:
    """Return the user's cases, optionally filtered by status, soonest deadline first."""
    # selectinload fetches all letters at once instead of one query per case.
    query = (
        select(Case).where(Case.user_id == user.id).options(selectinload(Case.letters))
    )
    summaries = [summarize_case(case) for case in db.scalars(query).all()]

    # Filter on the shown status, which follows from the letters.
    if status is not None:
        summaries = [case for case in summaries if case["status"] == status]
    return sort_by_next_deadline(summaries)


@router.post("", response_model=CaseRead, status_code=201)
def create_case(
    data: CaseCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Create a new case for the logged-in user."""
    case = Case(**data.model_dump(), user_id=user.id)
    db.add(case)
    db.commit()
    db.refresh(case)
    return summarize_case(case)


@router.get("/{case_id}", response_model=CaseDetail)
def get_case(
    case_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Return one case with all its letters."""
    return build_case_detail(get_case_or_404(case_id, db, user))


@router.patch("/{case_id}", response_model=CaseDetail)
def update_case(
    case_id: int,
    data: CaseUpdate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Change a case's details, for example its title."""
    case = get_case_or_404(case_id, db, user)

    # exclude_unset keeps only the fields that the request actually sent.
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(case, field, value)

    db.commit()
    db.refresh(case)
    return build_case_detail(case)


@router.delete("/{case_id}", status_code=204)
def delete_case(
    case_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
) -> None:
    """Delete a case and its letters, including their uploaded files."""
    case = get_case_or_404(case_id, db, user)
    file_names = [letter.file_path for letter in case.letters]

    db.delete(case)
    db.commit()

    for file_name in file_names:
        delete_file(file_name)