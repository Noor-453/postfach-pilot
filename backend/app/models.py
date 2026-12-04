"""Database tables of Postfach Pilot."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class User(Base):
    """A person with an account. Each user only sees her own cases and letters (NF1)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    # Stored in lower case, so "Nour@Mail.de" and "nour@mail.de" are the same account.
    email: Mapped[str] = mapped_column(String(254), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    # Only the Argon2 hash is stored, never the password itself (NF3).
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Deleting a user also deletes her cases (and with them her letters).
    cases: Mapped[list["Case"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", passive_deletes=True
    )


class Case(Base):
    """A Vorgang: a folder for one institution or one matter."""

    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'waiting', 'done')", name="status_valid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # The owner: every query for cases filters by this (NF1).
    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20), server_default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Deleting a case also deletes its letters.
    user: Mapped["User"] = relationship(back_populates="cases")

    # Always the same order: oldest letter first (letters without a date at the end),
    # so the list doesn't jump around after a change.
    letters: Mapped[list["Letter"]] = relationship(
        back_populates="case",
        cascade="all, delete-orphan",
        passive_deletes=True,
        order_by=lambda: (Letter.letter_date.asc().nulls_last(), Letter.id),
    )


class Letter(Base):
    """A Brief: one letter from an authority."""

    __tablename__ = "letters"
    __table_args__ = (
        CheckConstraint(
            "status IN ('open', 'waiting', 'done')", name="letter_status_valid"
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    case_id: Mapped[int] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), index=True
    )
    sender: Mapped[str] = mapped_column(String(200))
    letter_type: Mapped[str | None] = mapped_column(String(100))
    letter_date: Mapped[date | None] = mapped_column(Date)
    reference_number: Mapped[str | None] = mapped_column(String(100), index=True)
    # Numeric stores money exactly, unlike a float.
    amount: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    deadline: Mapped[date | None] = mapped_column(Date, index=True)
    file_path: Mapped[str | None] = mapped_column(String(500))
    # Each letter has its own status (one folder, several deadlines):
    # open = something to do, waiting = waiting for an answer, done = finished.
    status: Mapped[str] = mapped_column(String(20), server_default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    case: Mapped["Case"] = relationship(back_populates="letters")

    @property
    def has_file(self) -> bool:
        """Report whether a file was uploaded, without exposing its path."""
        return self.file_path is not None