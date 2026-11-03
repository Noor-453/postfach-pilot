"""Database connection and the base class for all tables."""

import os
from collections.abc import Iterator

from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

# The URL comes from compose.yml, so the password stays out of the code.
engine = create_engine(os.environ["DATABASE_URL"])

# Creates the sessions that the API will use to read and write data.
SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Parent class of all tables."""

    # Gives constraints predictable names, so migrations can change them later.
    metadata = MetaData(
        naming_convention={
            "ix": "ix_%(column_0_label)s",
            "uq": "uq_%(table_name)s_%(column_0_name)s",
            "ck": "ck_%(table_name)s_%(constraint_name)s",
            "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
            "pk": "pk_%(table_name)s",
        }
    )


def get_db() -> Iterator[Session]:
    """Give one request its own database session and always close it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()