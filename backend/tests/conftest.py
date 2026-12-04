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


TEST_PASSWORD = "test-passwort"


def log_in(client: TestClient, email: str, name: str = "Test") -> dict:
    """Register a user and send her token with every following request of this client."""
    response = client.post(
        "/api/auth/register",
        json={"email": email, "name": name, "password": TEST_PASSWORD},
    )
    assert response.status_code == 201
    client.headers["Authorization"] = f"Bearer {response.json()['access_token']}"
    return response.json()["user"]


@pytest.fixture(autouse=True)
def jwt_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    """Tests sign their tokens with a fixed key (long enough for HS256)."""
    monkeypatch.setenv("JWT_SECRET", "test-secret-only-for-pytest-0123456789abcdef")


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
    TestSession = sessionmaker(bind=test_engine)

    def get_test_db() -> Iterator[Session]:
        db = TestSession()
        try:
            yield db
        finally:
            db.close()

    # Endpoints now use the test database instead of the real one.
    app.dependency_overrides[get_db] = get_test_db

    # Every endpoint needs a login now (NF1). The shared client logs in as a
    # test user, so the existing tests keep working without changes.
    test_client = TestClient(app)
    log_in(test_client, "test@example.com")

    yield test_client

    # Everything below runs after the test has finished.
    app.dependency_overrides.clear()
    Base.metadata.drop_all(test_engine)


@pytest.fixture
def other_client(client: TestClient) -> Iterator[TestClient]:
    """A second, separate user (Bea) to check that users can't see each other's data.

    It depends on `client`, so the test database and the tables already exist.
    """
    second = TestClient(app)
    log_in(second, "bea@example.com", name="Bea")
    yield second