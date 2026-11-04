"""Calculations that several endpoints share."""

from datetime import date, timedelta
from typing import Any

from app.models import Case

# A deadline is urgent ("Dringend") if it's this close or has already passed.
URGENT_WITHIN_DAYS = 7


def find_next_deadline(case: Case, today: date) -> date | None:
    """Return the deadline that matters most for an unfinished case.

    This is the earliest upcoming deadline. If all deadlines have passed,
    it's the most recent one, which then counts as overdue.
    """
    if case.status == "done":
        return None

    deadlines = [letter.deadline for letter in case.letters if letter.deadline]
    if not deadlines:
        return None

    upcoming = [deadline for deadline in deadlines if deadline >= today]
    return min(upcoming) if upcoming else max(deadlines)


def is_case_urgent(case: Case, today: date) -> bool:
    """Check whether an unfinished case has a missed or approaching deadline."""
    if case.status == "done":
        return False

    urgent_limit = today + timedelta(days=URGENT_WITHIN_DAYS)
    return any(
        letter.deadline is not None and letter.deadline <= urgent_limit
        for letter in case.letters
    )


def summarize_case(case: Case) -> dict[str, Any]:
    """Combine a case's stored and calculated values for the API response."""
    today = date.today()

    return {
        "id": case.id,
        "title": case.title,
        "category": case.category,
        "status": case.status,
        "created_at": case.created_at,
        "letter_count": len(case.letters),
        "next_deadline": find_next_deadline(case, today),
        "is_urgent": is_case_urgent(case, today),
    }