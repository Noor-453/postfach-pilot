"""Tests for the deadline calculations."""

from datetime import date, timedelta

from app.models import Case, Letter
from app.services import URGENT_WITHIN_DAYS, find_next_deadline, summarize_case, sort_by_next_deadline

TODAY = date(2026, 11, 3)


def make_case(*deadlines: date | None, status: str = "open") -> Case:
    """Build a case with one letter per deadline, without saving anything."""
    letters = [Letter(sender="Test", deadline=deadline) for deadline in deadlines]
    return Case(title="Test", category="Test", status=status, letters=letters)


def days_from_today(days: int) -> date:
    """Return a date relative to the real current date."""
    return date.today() + timedelta(days=days)


def test_case_without_letters_has_no_deadline() -> None:
    assert find_next_deadline(make_case(), TODAY) is None


def test_letters_without_deadlines_are_ignored() -> None:
    assert find_next_deadline(make_case(None), TODAY) is None


def test_earliest_upcoming_deadline_is_chosen() -> None:
    case = make_case(date(2026, 12, 1), date(2026, 11, 8))

    assert find_next_deadline(case, TODAY) == date(2026, 11, 8)


def test_past_deadline_is_skipped_when_a_later_one_exists() -> None:
    """A new Mahnung replaces the deadline of the old Bescheid."""
    case = make_case(date(2026, 10, 20), date(2026, 11, 8))

    assert find_next_deadline(case, TODAY) == date(2026, 11, 8)


def test_deadline_today_still_counts_as_upcoming() -> None:
    case = make_case(date(2026, 10, 20), TODAY)

    assert find_next_deadline(case, TODAY) == TODAY


def test_most_recent_deadline_is_used_when_all_have_passed() -> None:
    case = make_case(date(2026, 9, 1), date(2026, 10, 20))

    assert find_next_deadline(case, TODAY) == date(2026, 10, 20)


def test_finished_case_has_no_deadline() -> None:
    case = make_case(date(2026, 11, 8), status="done")

    assert find_next_deadline(case, TODAY) is None


def test_deadline_on_the_limit_is_urgent() -> None:
    case = make_case(days_from_today(URGENT_WITHIN_DAYS))

    assert summarize_case(case)["is_urgent"] is True


def test_deadline_after_the_limit_is_not_urgent() -> None:
    case = make_case(days_from_today(URGENT_WITHIN_DAYS + 1))

    assert summarize_case(case)["is_urgent"] is False


def test_overdue_deadline_is_urgent() -> None:
    case = make_case(days_from_today(-1))

    assert summarize_case(case)["is_urgent"] is True


def test_finished_case_is_not_urgent() -> None:
    case = make_case(days_from_today(1), status="done")

    assert summarize_case(case)["is_urgent"] is False


def test_case_summary_counts_letters() -> None:
    case = make_case(None, days_from_today(30))

    assert summarize_case(case)["letter_count"] == 2



def test_passed_deadline_stays_urgent_when_no_later_one_exists() -> None:
    """A missed deadline stays urgent until the case is marked as done."""
    most_recent = days_from_today(-1)
    case = make_case(days_from_today(-30), most_recent)

    summary = summarize_case(case)

    assert summary["next_deadline"] == most_recent
    assert summary["is_urgent"] is True


def test_missed_deadline_stays_urgent_when_a_later_one_is_far_away() -> None:
    """A missed deadline stays urgent until the case is marked as done."""
    later = days_from_today(URGENT_WITHIN_DAYS + 1)
    case = make_case(days_from_today(-1), later)

    summary = summarize_case(case)

    assert summary["next_deadline"] == later
    assert summary["is_urgent"] is True

def test_passed_deadline_is_reported_as_missed() -> None:
    """A passed deadline counts even when a later one is far away."""
    case = make_case(days_from_today(-1), days_from_today(URGENT_WITHIN_DAYS + 1))

    assert summarize_case(case)["has_missed_deadline"] is True


def test_deadline_today_is_not_missed_yet() -> None:
    """A deadline can still be met on the day itself."""
    case = make_case(days_from_today(0))

    assert summarize_case(case)["has_missed_deadline"] is False


def test_done_case_has_no_missed_deadline() -> None:
    """A finished case no longer needs a warning."""
    case = make_case(days_from_today(-1))
    case.status = "done"

    assert summarize_case(case)["has_missed_deadline"] is False



def test_missed_deadline_sorts_before_sooner_upcoming_deadline() -> None:
    """A missed deadline comes first, even if its next deadline is far away."""
    missed = {"has_missed_deadline": True, "next_deadline": days_from_today(30)}
    upcoming = {"has_missed_deadline": False, "next_deadline": days_from_today(3)}

    assert sort_by_next_deadline([upcoming, missed]) == [missed, upcoming]

# --- Amount still to pay (start page cards) ---------------------------------


def test_open_amount_is_the_newest_unfinished_letter() -> None:
    """A reminder repeats the debt: show its amount, don't add both letters up."""
    from decimal import Decimal

    case = Case(title="Test", category="Test", status="open", letters=[
        Letter(sender="A", letter_date=date(2026, 10, 1), amount=Decimal("55.08")),
        Letter(sender="Mahnung", letter_date=date(2026, 11, 1), amount=Decimal("110.16")),
        Letter(sender="C", letter_date=date(2026, 11, 20), amount=Decimal("99.99"), status="done"),
        Letter(sender="D", letter_date=date(2026, 11, 25)),  # no amount, doesn't count
    ])

    assert summarize_case(case)["open_amount"] == Decimal("110.16")


def test_open_amount_is_none_without_amounts() -> None:
    case = make_case(days_from_today(5))

    assert summarize_case(case)["open_amount"] is None