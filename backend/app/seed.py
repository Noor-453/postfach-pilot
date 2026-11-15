"""Fill the database with demo data.

Run with: docker compose exec backend python -m app.seed
WARNING: deletes ALL cases, letters and uploaded files first.
"""

import os
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

from sqlalchemy import text

from app.database import SessionLocal
from app.models import Case, Letter


def days(offset: int) -> date:
    """Date relative to today, so the demo shows the right colours on any day."""
    return date.today() + timedelta(days=offset)


def build_demo_cases() -> list[Case]:
    """One case for every situation the rules handle."""
    return [
        # Missed deadline -> dringend (red)
        Case(
            title="Rundfunkbeitrag 4. Quartal",
            category="Beitragsservice",
            status="open",
            letters=[
                Letter(
                    sender="ARD ZDF Deutschlandradio Beitragsservice",
                    letter_type="Zahlungsaufforderung",
                    letter_date=days(-20),
                    reference_number="123 456 789",
                    amount=Decimal("55.08"),
                    deadline=days(-3),
                ),
            ],
        ),
        # Deadline within 7 days -> dringend
        Case(
            title="Immatrikulationsbescheinigung nachreichen",
            category="Krankenkasse",
            status="open",
            letters=[
                Letter(
                    sender="Techniker Krankenkasse",
                    letter_type="Anforderung Nachweis",
                    letter_date=days(-10),
                    reference_number="TK-2026-48213",
                    deadline=days(5),
                ),
            ],
        ),
        # Deadline later on -> offen
        Case(
            title="Steuererklärung 2025",
            category="Finanzamt",
            status="open",
            letters=[
                Letter(
                    sender="Finanzamt Charlottenburg",
                    letter_type="Erinnerung Abgabe",
                    letter_date=days(-7),
                    reference_number="27/123/45678",
                    deadline=days(30),
                ),
            ],
        ),
        # Waiting for an answer, two letters in one case -> wartend
        Case(
            title="Aufenthaltstitel verlängern",
            category="Behörde",
            status="waiting",
            letters=[
                Letter(
                    sender="Landesamt für Einwanderung Berlin",
                    letter_type="Eingangsbestätigung",
                    letter_date=days(-25),
                    reference_number="LEA-2026-0815",
                ),
                Letter(
                    sender="Landesamt für Einwanderung Berlin",
                    letter_type="Anforderung Unterlagen",
                    letter_date=days(-4),
                    reference_number="LEA-2026-0815",
                    deadline=days(14),
                ),
            ],
        ),
        # Already handled -> erledigt (old deadline no longer counts)
        Case(
            title="Kontoführungsgebühren",
            category="Bank",
            status="done",
            letters=[
                Letter(
                    sender="Berliner Sparkasse",
                    letter_type="Mitteilung Gebührenänderung",
                    letter_date=days(-50),
                    amount=Decimal("4.95"),
                    deadline=days(-40),
                ),
            ],
        ),
    ]


def delete_uploaded_files() -> None:
    """Remove old uploads, since their letters no longer exist."""
    upload_dir = Path(os.environ.get("UPLOAD_DIR", "/app/uploads"))
    if not upload_dir.exists():
        return
    for file in upload_dir.iterdir():
        if file.is_file():
            file.unlink()


def main() -> None:
    with SessionLocal() as db:
        # Empty both tables and restart the IDs at 1
        db.execute(text("TRUNCATE letters, cases RESTART IDENTITY CASCADE"))
        cases = build_demo_cases()
        db.add_all(cases)
        db.commit()
    delete_uploaded_files()
    print(f"Demo-Daten angelegt: {len(cases)} Vorgänge.")


if __name__ == "__main__":
    main()