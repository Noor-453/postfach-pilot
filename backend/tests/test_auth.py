"""Tests for register, login and the token (F1, NF1, NF3).

The shared `client` is already logged in as test@example.com (see conftest.py).
`other_client` is a second user, Bea, who must never see the first user's data.
"""

from datetime import datetime, timedelta, timezone

import jwt
from fastapi.testclient import TestClient
from sqlalchemy import Engine, select
from sqlalchemy.orm import Session

from app.main import app
from app.models import User

# The same values as in conftest.py.
TEST_PASSWORD = "test-passwort"
TEST_SECRET = "test-secret-only-for-pytest-0123456789abcdef"


def log_in_with_form(client: TestClient, email: str, password: str):
    """Send the login form the same way the frontend and /docs do."""
    return client.post(
        "/api/auth/login", data={"username": email, "password": password}
    )


def create_case(client: TestClient, title: str = "Finanzamt") -> int:
    response = client.post("/api/cases", json={"title": title, "category": "Steuern"})
    assert response.status_code == 201
    return response.json()["id"]


def create_letter(client: TestClient, case_id: int) -> int:
    response = client.post(
        "/api/letters",
        json={"case_id": case_id, "sender": "Finanzamt", "reference_number": "27/123/45678"},
    )
    assert response.status_code == 201
    return response.json()["id"]


# --- Register -------------------------------------------------------------


def test_register_returns_token_and_user(client: TestClient) -> None:
    response = TestClient(app).post(
        "/api/auth/register",
        json={"email": "  Neu@Example.com ", "name": "Neu", "password": TEST_PASSWORD},
    )

    assert response.status_code == 201
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    # Email is stored trimmed and in lower case, so login works however it is typed.
    assert body["user"]["email"] == "neu@example.com"
    assert body["user"]["name"] == "Neu"
    assert "password" not in body["user"]
    assert "password_hash" not in body["user"]


def test_register_with_existing_email_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": "TEST@example.com", "name": "Doppelt", "password": TEST_PASSWORD},
    )

    assert response.status_code == 409


def test_register_with_short_password_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": "kurz@example.com", "name": "Kurz", "password": "1234567"},
    )

    assert response.status_code == 422


def test_register_with_invalid_email_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/auth/register",
        json={"email": "keine-mail", "name": "X", "password": TEST_PASSWORD},
    )

    assert response.status_code == 422


# --- Login ----------------------------------------------------------------


def test_login_with_correct_password(client: TestClient) -> None:
    response = log_in_with_form(TestClient(app), "test@example.com", TEST_PASSWORD)

    assert response.status_code == 200
    assert response.json()["user"]["email"] == "test@example.com"


def test_login_ignores_case_of_email(client: TestClient) -> None:
    response = log_in_with_form(TestClient(app), "Test@Example.COM", TEST_PASSWORD)

    assert response.status_code == 200


def test_login_with_wrong_password_is_rejected(client: TestClient) -> None:
    response = log_in_with_form(TestClient(app), "test@example.com", "falsches-passwort")

    assert response.status_code == 401
    assert "access_token" not in response.json()


def test_unknown_email_gets_the_same_answer_as_wrong_password(client: TestClient) -> None:
    """Nobody can find out which emails have an account."""
    wrong_password = log_in_with_form(TestClient(app), "test@example.com", "falsch-falsch")
    unknown_email = log_in_with_form(TestClient(app), "gibtsnicht@example.com", TEST_PASSWORD)

    assert unknown_email.status_code == wrong_password.status_code == 401
    assert unknown_email.json() == wrong_password.json()


def test_password_is_stored_only_as_hash(client: TestClient, test_engine: Engine) -> None:
    """NF3: the database holds an Argon2 hash, never the password itself."""
    with Session(test_engine) as db:
        user = db.scalar(select(User).where(User.email == "test@example.com"))

    assert user is not None
    assert user.password_hash != TEST_PASSWORD
    assert user.password_hash.startswith("$argon2")


# --- Token ----------------------------------------------------------------


def test_me_returns_the_logged_in_user(client: TestClient) -> None:
    response = client.get("/api/auth/me")

    assert response.status_code == 200
    assert response.json()["email"] == "test@example.com"


def test_without_token_data_is_not_reachable(client: TestClient) -> None:
    anonymous = TestClient(app)

    assert anonymous.get("/api/cases").status_code == 401
    assert anonymous.get("/api/dashboard").status_code == 401
    assert anonymous.get("/api/auth/me").status_code == 401
    assert anonymous.post("/api/cases", json={"title": "X", "category": "Y"}).status_code == 401


def test_invalid_token_is_rejected(client: TestClient) -> None:
    anonymous = TestClient(app)
    anonymous.headers["Authorization"] = "Bearer das-ist-kein-token"

    assert anonymous.get("/api/cases").status_code == 401


def test_expired_token_is_rejected(client: TestClient) -> None:
    me = client.get("/api/auth/me").json()
    expired = jwt.encode(
        {"sub": str(me["id"]), "exp": datetime.now(timezone.utc) - timedelta(minutes=1)},
        TEST_SECRET,
        algorithm="HS256",
    )
    anonymous = TestClient(app)
    anonymous.headers["Authorization"] = f"Bearer {expired}"

    assert anonymous.get("/api/cases").status_code == 401


def test_token_signed_with_another_secret_is_rejected(client: TestClient) -> None:
    me = client.get("/api/auth/me").json()
    forged = jwt.encode(
        {"sub": str(me["id"]), "exp": datetime.now(timezone.utc) + timedelta(hours=1)},
        "ein-ganz-anderes-geheimnis-0123456789abcdef",
        algorithm="HS256",
    )
    anonymous = TestClient(app)
    anonymous.headers["Authorization"] = f"Bearer {forged}"

    assert anonymous.get("/api/cases").status_code == 401


# --- Each user sees only her own data (NF1) -------------------------------


def test_other_user_does_not_see_my_cases(client: TestClient, other_client: TestClient) -> None:
    create_case(client)

    assert len(client.get("/api/cases").json()) == 1
    assert other_client.get("/api/cases").json() == []
    assert other_client.get("/api/dashboard").json()["total_cases"] == 0


def test_other_user_cannot_open_change_or_delete_my_case(
    client: TestClient, other_client: TestClient
) -> None:
    case_id = create_case(client)

    assert other_client.get(f"/api/cases/{case_id}").status_code == 404
    assert other_client.patch(f"/api/cases/{case_id}", json={"title": "Weg"}).status_code == 404
    assert other_client.delete(f"/api/cases/{case_id}").status_code == 404
    # The case is still there and unchanged for its owner.
    assert client.get(f"/api/cases/{case_id}").json()["title"] == "Finanzamt"


def test_other_user_cannot_open_change_or_delete_my_letter(
    client: TestClient, other_client: TestClient
) -> None:
    letter_id = create_letter(client, create_case(client))

    assert other_client.get(f"/api/letters/{letter_id}").status_code == 404
    assert other_client.patch(f"/api/letters/{letter_id}", json={"sender": "X"}).status_code == 404
    assert other_client.delete(f"/api/letters/{letter_id}").status_code == 404
    assert client.get(f"/api/letters/{letter_id}").json()["sender"] == "Finanzamt"


def test_other_user_cannot_put_a_letter_into_my_case(
    client: TestClient, other_client: TestClient
) -> None:
    case_id = create_case(client)

    response = other_client.post("/api/letters", json={"case_id": case_id, "sender": "X"})

    assert response.status_code == 404
    assert client.get(f"/api/cases/{case_id}").json()["letter_count"] == 0


def test_other_user_cannot_move_her_letter_into_my_case(
    client: TestClient, other_client: TestClient
) -> None:
    my_case = create_case(client)
    her_letter = create_letter(other_client, create_case(other_client, "Bank"))

    response = other_client.patch(f"/api/letters/{her_letter}", json={"case_id": my_case})

    assert response.status_code == 404
    assert client.get(f"/api/cases/{my_case}").json()["letter_count"] == 0