"""The shape of the data that the API accepts and returns."""

from datetime import date, datetime
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

CaseStatus = Literal["open", "waiting", "done"]


class InputSchema(BaseModel):
    """Parent of all input schemas: removes spaces around text."""

    model_config = ConfigDict(str_strip_whitespace=True)


class CaseCreate(InputSchema):
    """Data needed to create a case."""

    title: str = Field(min_length=1, max_length=200)
    category: str = Field(min_length=1, max_length=50)


class CaseUpdate(InputSchema):
    """Case fields that can be changed.

    Required columns are typed without None: they can be left out,
    but they can't be set to null.
    """

    title: str = Field(default=None, min_length=1, max_length=200)
    category: str = Field(default=None, min_length=1, max_length=50)
    status: CaseStatus = Field(default=None)


class LetterCreate(InputSchema):
    """Data needed to create a letter."""

    case_id: int
    sender: str = Field(min_length=1, max_length=200)
    letter_type: str | None = Field(default=None, max_length=100)
    letter_date: date | None = None
    reference_number: str | None = Field(default=None, max_length=100)
    amount: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    deadline: date | None = None


class LetterUpdate(InputSchema):
    """Letter fields that can be corrected, including the assigned case."""

    case_id: int = Field(default=None)
    sender: str = Field(default=None, min_length=1, max_length=200)
    letter_type: str | None = Field(default=None, max_length=100)
    letter_date: date | None = None
    reference_number: str | None = Field(default=None, max_length=100)
    amount: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    deadline: date | None = None
    # Each letter has its own status: open, waiting or done
    status: CaseStatus = Field(default=None)


class LetterRead(BaseModel):
    """A letter as the API returns it."""

    # Allows building this schema directly from a database object.
    model_config = ConfigDict(from_attributes=True)

    id: int
    case_id: int
    sender: str
    letter_type: str | None
    letter_date: date | None
    reference_number: str | None
    amount: Decimal | None
    deadline: date | None
    has_file: bool
    status: CaseStatus
    created_at: datetime


class CaseRead(BaseModel):
    """A case with the values calculated for the dashboard."""

    id: int
    title: str
    category: str
    status: CaseStatus
    created_at: datetime
    letter_count: int
    next_deadline: date | None
    is_urgent: bool
    has_missed_deadline: bool
    # Sum of the amounts of the unfinished letters (shown on the start page cards)
    open_amount: Decimal | None = None


class CaseDetail(CaseRead):
    """A case with all its letters."""

    letters: list[LetterRead]


class DashboardRead(BaseModel):
    """The data for the Dashboard screen."""

    total_cases: int
    urgent: int
    open: int
    waiting: int
    done: int
    open_cases: list[CaseRead]


# --- Login (F1, NF3) -------------------------------------------------------

# Spaces around the email and name are removed; the password is kept exactly as typed.
Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=254,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$",
    ),
]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]


class UserCreate(BaseModel):
    """Data needed to register."""

    email: Email
    name: Name
    password: str = Field(min_length=8, max_length=128)


class UserRead(BaseModel):
    """A user as the API returns it (never with the password hash)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    name: str


class TokenRead(BaseModel):
    """What the frontend gets after registering or logging in."""

    access_token: str
    token_type: str = "bearer"
    user: UserRead


class UserUpdate(BaseModel):
    """Change the name shown in the app."""

    name: Name


class PasswordChange(BaseModel):
    """The current password proves it is really the user, then the new one is set."""

    current_password: str = Field(max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


class AccountDelete(BaseModel):
    """Deleting the account needs the password once more."""

    password: str = Field(max_length=128)