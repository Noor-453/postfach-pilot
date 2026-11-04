"""Shared test setup: a separate test database and a test client."""

import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session, sessionmaker

from app.database import Base, get_db
from app.main import app

# Same database server as the app, but a database of its own.
MAIN_URL = make_url(os.environ["DATABASE_URL"])
TEST_DATABASE = f"{MAIN_URL.database}_test"
TEST_URL = MAIN_URL.set(database=TEST_DATABASE)


def create_test_database() -> None:
    """Create the test database if it doesn't exist yet."""
    # CREATE DATABASE can't run inside a transaction, so this uses AUTOCOMMIT.
    engine = create_engine(MAIN_URL, isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": TEST_DATABASE},
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE}"'))
    engine.dispose()


@pytest.fixture(scope="session")
def test_engine() -> Iterator[Engine]:
    """Connect to the test database once for the whole test run."""
    create_test_database()
    engine = create_engine(TEST_URL)
    yield engine
    engine.dispose()


@pytest.fixture
def client(
    test_engine: Engine, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[TestClient]:
    """Give each test a client, empty tables and an empty upload folder."""
    monkeypatch.setenv("UPLOAD_DIR", str(tmp_path))
    Base.metadata.create_all(test_engine)
    """Give each test a client and empty tables."""
    Base.metadata.create_all(test_engine)
    TestSession = sessionmaker(bind=test_engine)

    def get_test_db() -> Iterator[Session]:
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    # Endpoints now use the test database instead of the real one.
    app.dependency_overrides[get_db] = get_test_db

    yield TestClient(app)

    # Everything below runs after the test has finished.
    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)