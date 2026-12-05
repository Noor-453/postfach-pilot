"""Calculations that several endpoints share."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from app.models import Case, Letter

# A deadline is urgent ("Dringend") if it's this close or has already passed.
URGENT_WITHIN_DAYS = 7


def status_of(letter: Letter) -> str:
    """A letter's status. A letter that isn't saved yet has none, so it counts as open."""
    return letter.status or "open"


def active_letters(case: Case) -> list[Letter]:
    """Letters that are not finished yet (open or waiting); only their deadlines count."""
    return [letter for letter in case.letters if status_of(letter) != "done"]


def effective_status(case: Case) -> str:
    """The folder's status follows from its letters.

    Any open letter -> open; otherwise any waiting letter -> waiting;
    otherwise (all letters done) -> done. A folder without letters, or one
    that was closed as a whole before letters had their own status, keeps
    its stored status.
    """
    if case.status == "done" or not case.letters:
        return case.status

    statuses = {status_of(letter) for letter in case.letters}
    if "open" in statuses:
        return "open"
    if "waiting" in statuses:
        return "waiting"
    return "done"


def find_next_deadline(case: Case, today: date) -> date | None:
    """Return the deadline that matters most for an unfinished case.

    Only letters that are not done count. This is the earliest upcoming
    deadline. If all deadlines have passed, it's the most recent one,
    which then counts as overdue.
    """
    if effective_status(case) == "done":
        return None

    deadlines = [letter.deadline for letter in active_letters(case) if letter.deadline]
    if not deadlines:
        return None

    upcoming = [deadline for deadline in deadlines if deadline >= today]
    return min(upcoming) if upcoming else max(deadlines)


def is_case_urgent(case: Case, today: date) -> bool:
    """Check whether an unfinished letter has a missed or close deadline."""
    if effective_status(case) == "done":
        return False

    urgent_limit = today + timedelta(days=URGENT_WITHIN_DAYS)
    return any(
        letter.deadline is not None and letter.deadline <= urgent_limit
        for letter in active_letters(case)
    )


def has_missed_deadline(case: Case, today: date) -> bool:
    """Check whether an unfinished letter has a deadline that has passed."""
    if effective_status(case) == "done":
        return False

    return any(
        letter.deadline is not None and letter.deadline < today
        for letter in active_letters(case)
    )


def open_amount(case: Case) -> Decimal | None:
    """What is still to pay in this folder: the amount of the newest unfinished letter.

    Not the sum: a reminder (Mahnung) usually repeats the amount of the earlier
    letter, so adding both would count the same debt twice.
    None if no unfinished letter has an amount (shown as "no amount", not 0 €).
    """
    with_amount = [letter for letter in active_letters(case) if letter.amount is not None]
    if not with_amount:
        return None
    # Newest letter first; letters without a date count as oldest
    newest = max(with_amount, key=lambda letter: (letter.letter_date or date.min, letter.id or 0))
    return newest.amount


def summarize_case(case: Case) -> dict[str, Any]:
    """Combine a case's stored and calculated values for the API response."""
    today = date.today()

    return {
        "id": case.id,
        "title": case.title,
        "category": case.category,
        "status": effective_status(case),
        "created_at": case.created_at,
        "letter_count": len(case.letters),
        "next_deadline": find_next_deadline(case, today),
        "is_urgent": is_case_urgent(case, today),
        "has_missed_deadline": has_missed_deadline(case, today),
        "open_amount": open_amount(case),
    }


def sort_by_next_deadline(summaries: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Put missed deadlines first, then the soonest deadline, then no deadline."""
    return sorted(
        summaries,
        key=lambda case: (
            not case["has_missed_deadline"],
            case["next_deadline"] or date.max,
        ),
    )


def count_by_status(summaries: list[dict[str, Any]]) -> dict[str, int]:
    """Count cases for the Postfach-Status, placing each case in one group."""
    counts = {"urgent": 0, "open": 0, "waiting": 0, "done": 0}

    for case in summaries:
        group = "urgent" if case["is_urgent"] else case["status"]
        counts[group] += 1

    return counts