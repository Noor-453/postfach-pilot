"""Tests for the case endpoints."""

from typing import Any

from fastapi.testclient import TestClient


def create_case(client: TestClient, title: str = "Rundfunkbeitrag") -> dict[str, Any]:
    """Create a case through the API and return it."""
    response = client.post(
        "/api/cases", json={"title": title, "category": "Beitragsservice"}
    )
    assert response.status_code == 201
    return response.json()


def test_create_case(client: TestClient) -> None:
    """A new case is saved with the default status and no letters."""
    case = create_case(client)

    assert case["title"] == "Rundfunkbeitrag"
    assert case["status"] == "open"
    assert case["letter_count"] == 0
    assert case["next_deadline"] is None
    assert case["is_urgent"] is False


def test_create_case_rejects_blank_title(client: TestClient) -> None:
    """A title containing only spaces counts as empty."""
    response = client.post("/api/cases", json={"title": "   ", "category": "Bank"})

    assert response.status_code == 422


def test_list_cases_starts_empty(client: TestClient) -> None:
    """Each test starts with empty tables."""
    response = client.get("/api/cases")

    assert response.status_code == 200
    assert response.json() == []


def test_list_cases_filters_by_status(client: TestClient) -> None:
    """The status filter returns only matching cases."""
    create_case(client, title="Still open")
    finished = create_case(client, title="Finished")
    client.patch(f"/api/cases/{finished['id']}", json={"status": "done"})

    response = client.get("/api/cases", params={"status": "done"})

    assert [case["title"] for case in response.json()] == ["Finished"]


def test_get_case_includes_letters(client: TestClient) -> None:
    """The detail view includes a list of letters."""
    case = create_case(client)

    response = client.get(f"/api/cases/{case['id']}")

    assert response.status_code == 200
    assert response.json()["letters"] == []


def test_get_unknown_case_returns_404(client: TestClient) -> None:
    """Asking for a case that doesn't exist gives a clear error."""
    response = client.get("/api/cases/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Case not found"


def test_update_status_keeps_other_fields(client: TestClient) -> None:
    """PATCH changes only the fields that were sent."""
    case = create_case(client)

    response = client.patch(f"/api/cases/{case['id']}", json={"status": "done"})

    assert response.status_code == 200
    assert response.json()["status"] == "done"
    assert response.json()["title"] == "Rundfunkbeitrag"


def test_update_rejects_invalid_status(client: TestClient) -> None:
    """Only open, waiting and done are allowed."""
    case = create_case(client)

    response = client.patch(f"/api/cases/{case['id']}", json={"status": "invalid"})

    assert response.status_code == 422


def test_update_rejects_null_title(client: TestClient) -> None:
    """A required field can be left out, but it can't be set to null."""
    case = create_case(client)

    response = client.patch(f"/api/cases/{case['id']}", json={"title": None})

    assert response.status_code == 422


def test_delete_case(client: TestClient) -> None:
    """A deleted case can no longer be found."""
    case = create_case(client)

    response = client.delete(f"/api/cases/{case['id']}")

    assert response.status_code == 204
    assert client.get(f"/api/cases/{case['id']}").status_code == 404


def test_delete_unknown_case_returns_404(client: TestClient) -> None:
    """Deleting a case that doesn't exist gives a clear error."""
    response = client.delete("/api/cases/999999")

    assert response.status_code == 404