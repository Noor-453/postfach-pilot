"""Tests for the profile: change name, change password, delete the account."""

import io

from fastapi.testclient import TestClient
from PIL import Image

from app.main import app

TEST_PASSWORD = "test-passwort"  # the same as in conftest.py


def log_in_with_form(email: str, password: str):
    return TestClient(app).post("/api/auth/login", data={"username": email, "password": password})


def png_bytes() -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (20, 20), "white").save(buffer, format="PNG")
    return buffer.getvalue()


# --- Name --------------------------------------------------------------------


def test_change_name(client: TestClient) -> None:
    response = client.patch("/api/auth/me", json={"name": "  Nour  "})

    assert response.status_code == 200
    assert response.json()["name"] == "Nour"
    assert client.get("/api/auth/me").json()["name"] == "Nour"


def test_empty_name_is_rejected(client: TestClient) -> None:
    assert client.patch("/api/auth/me", json={"name": "   "}).status_code == 422


# --- Password ----------------------------------------------------------------


def test_change_password(client: TestClient) -> None:
    response = client.post(
        "/api/auth/password",
        json={"current_password": TEST_PASSWORD, "new_password": "neues-passwort"},
    )

    assert response.status_code == 204
    assert log_in_with_form("test@example.com", "neues-passwort").status_code == 200
    assert log_in_with_form("test@example.com", TEST_PASSWORD).status_code == 401


def test_wrong_current_password_is_rejected_without_logging_out(client: TestClient) -> None:
    """400 instead of 401: the frontend logs out on 401."""
    response = client.post(
        "/api/auth/password",
        json={"current_password": "falsch-falsch", "new_password": "neues-passwort"},
    )

    assert response.status_code == 400
    assert log_in_with_form("test@example.com", TEST_PASSWORD).status_code == 200


def test_new_password_too_short_is_rejected(client: TestClient) -> None:
    response = client.post(
        "/api/auth/password", json={"current_password": TEST_PASSWORD, "new_password": "kurz"}
    )

    assert response.status_code == 422


# --- Delete account ----------------------------------------------------------


def test_delete_account_removes_user_folders_letters_and_files(client: TestClient, tmp_path) -> None:
    case_id = client.post("/api/cases", json={"title": "Finanzamt", "category": "Steuern"}).json()["id"]
    letter_id = client.post("/api/letters", json={"case_id": case_id, "sender": "Finanzamt"}).json()["id"]
    upload = client.post(f"/api/letters/{letter_id}/file", files={"file": ("brief.png", png_bytes())})
    assert upload.status_code == 200
    assert any(tmp_path.iterdir())  # the file is stored

    response = client.post("/api/auth/delete-account", json={"password": TEST_PASSWORD})

    assert response.status_code == 204
    assert not any(tmp_path.iterdir())  # the file is gone
    assert client.get("/api/auth/me").status_code == 401  # the token no longer works
    assert log_in_with_form("test@example.com", TEST_PASSWORD).status_code == 401


def test_delete_account_needs_the_right_password(client: TestClient) -> None:
    response = client.post("/api/auth/delete-account", json={"password": "falsch-falsch"})

    assert response.status_code == 400
    assert client.get("/api/auth/me").status_code == 200


def test_deleting_my_account_keeps_other_users_data(
    client: TestClient, other_client: TestClient
) -> None:
    bea_case = other_client.post("/api/cases", json={"title": "Bea", "category": "Bank"}).json()["id"]

    client.post("/api/auth/delete-account", json={"password": TEST_PASSWORD})

    assert other_client.get(f"/api/cases/{bea_case}").status_code == 200


def test_profile_needs_login(client: TestClient) -> None:
    anonymous = TestClient(app)

    assert anonymous.patch("/api/auth/me", json={"name": "X"}).status_code == 401
    assert anonymous.post("/api/auth/delete-account", json={"password": "x"}).status_code == 401