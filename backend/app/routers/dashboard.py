"""API endpoint for the Dashboard screen."""

from typing import Any

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.auth import get_current_user
from app.database import get_db
from app.models import Case, User
from app.schemas import DashboardRead
from app.services import count_by_status, sort_by_next_deadline, summarize_case

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("", response_model=DashboardRead)
def get_dashboard(
    db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> dict[str, Any]:
    """Return the current status of the user's cases and the unfinished ones."""
    # selectinload fetches all letters at once instead of one query per case.
    query = (
        select(Case).where(Case.user_id == user.id).options(selectinload(Case.letters))
    )
    summaries = [summarize_case(case) for case in db.scalars(query).all()]
    unfinished = [case for case in summaries if case["status"] != "done"]

    return {
        "total_cases": len(summaries),
        **count_by_status(summaries),
        "open_cases": sort_by_next_deadline(unfinished),
    }