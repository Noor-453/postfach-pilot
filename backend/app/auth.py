"""Login: registering, signing in and finding out who sends a request (F1, NF1, NF3).

Passwords are stored only as Argon2 hashes (NF3). After registering or
logging in, the frontend gets a signed token (JWT) and sends it with every
request in the header "Authorization: Bearer <token>". get_current_user()
reads that header; every endpoint that shows data depends on it.
"""

import os
from datetime import UTC, datetime, timedelta

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from pwdlib import PasswordHash
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Case, Letter, User
from app.schemas import AccountDelete, PasswordChange, TokenRead, UserCreate, UserRead, UserUpdate
from app.storage import delete_file

ALGORITHM = "HS256"

# Argon2: the current recommendation for storing passwords (slow on purpose, salted).
password_hash = PasswordHash.recommended()

# Used when an email is unknown, so the answer takes as long as for a wrong password.
DUMMY_HASH = password_hash.hash("dummy-password")

# tokenUrl makes the "Authorize" button in /docs work.
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

router = APIRouter(prefix="/api/auth", tags=["Auth"])

NOT_LOGGED_IN = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Not logged in or session expired",
    headers={"WWW-Authenticate": "Bearer"},
)


def get_secret() -> str:
    """The key that signs tokens. It lives in .env, never in the code."""
    secret = os.environ.get("JWT_SECRET")
    if not secret:
        raise RuntimeError("JWT_SECRET is missing in .env")
    return secret


def token_lifetime() -> timedelta:
    """How long a login stays valid (JWT_EXPIRE_HOURS in .env, default 24 hours)."""
    return timedelta(hours=int(os.environ.get("JWT_EXPIRE_HOURS", "24")))


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_token(user_id: int) -> str:
    """A signed token that says "this is user X" until it expires."""
    expires = datetime.now(UTC) + token_lifetime()
    return jwt.encode({"sub": str(user_id), "exp": expires}, get_secret(), algorithm=ALGORITHM)


def get_current_user(
    token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)
) -> User:
    """Return the logged-in user, or stop the request with 401."""
    try:
        payload = jwt.decode(token, get_secret(), algorithms=[ALGORITHM])
        user_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError):
        # Covers a changed, broken or expired token.
        raise NOT_LOGGED_IN from None

    user = db.get(User, user_id)
    if user is None:
        raise NOT_LOGGED_IN
    return user


def token_response(user: User) -> dict:
    return {"access_token": create_token(user.id), "token_type": "bearer", "user": user}


@router.post("/register", response_model=TokenRead, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)) -> dict:
    """Create an account and log in right away."""
    if db.scalar(select(User).where(User.email == data.email)) is not None:
        raise HTTPException(status_code=409, detail="This email is already registered")

    user = User(email=data.email, name=data.name, password_hash=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return token_response(user)


@router.post("/login", response_model=TokenRead)
def login(
    form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)
) -> dict:
    """Log in with email (sent as "username") and password."""
    email = form.username.strip().lower()
    user = db.scalar(select(User).where(User.email == email))

    # Same answer for an unknown email and a wrong password,
    # so nobody can find out which emails have an account.
    if user is None:
        verify_password(form.password, DUMMY_HASH)
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    if not verify_password(form.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    return token_response(user)


@router.get("/me", response_model=UserRead)
def read_me(user: User = Depends(get_current_user)) -> User:
    """Return the logged-in user (the frontend uses this to show the name)."""
    return user


# --- Profile -----------------------------------------------------------------
# A wrong current password gives 400, not 401: 401 means "not logged in" and
# would log the user out in the frontend.
WRONG_PASSWORD = HTTPException(status_code=400, detail="The password is wrong")


@router.patch("/me", response_model=UserRead)
def update_me(
    data: UserUpdate, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> User:
    """Change the user's name."""
    user.name = data.name
    db.commit()
    db.refresh(user)
    return user


@router.post("/password", status_code=204)
def change_password(
    data: PasswordChange, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    """Set a new password after checking the current one (NF3: stored only as a hash)."""
    if not verify_password(data.current_password, user.password_hash):
        raise WRONG_PASSWORD
    user.password_hash = hash_password(data.new_password)
    db.commit()


@router.post("/delete-account", status_code=204)
def delete_account(
    data: AccountDelete, db: Session = Depends(get_db), user: User = Depends(get_current_user)
) -> None:
    """Delete the account with all folders, letters and uploaded files (GDPR: right to erasure).

    The database deletes folders and letters itself (ON DELETE CASCADE);
    the files on disk are deleted here.
    """
    if not verify_password(data.password, user.password_hash):
        raise WRONG_PASSWORD

    file_names = db.scalars(
        select(Letter.file_path).join(Letter.case).where(Case.user_id == user.id)
    ).all()
    db.delete(user)
    db.commit()
    for file_name in file_names:
        delete_file(file_name)