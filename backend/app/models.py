"""Database tables of Postfach Pilot."""

from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Case(Base):
    """A Vorgang: a group of related letters."""

    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'waiting', 'done')", name="status_valid"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    category: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20), server_default="open")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # Deleting a case also deletes its letters.
    letters: Mapped[list["Letter"]] = relationship(
        back_populates="case", cascade="all, delete-orphan", passive_deletes=True
    )


class Letter(Base):
    """A Brief: one letter from an authority."""

    __tablename__ = "letters"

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
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    case: Mapped["Case"] = relationship(back_populates="letters")

    @property
    def has_file(self) -> bool:
        """Report whether a file was uploaded, without exposing its path."""
        return self.file_path is not None