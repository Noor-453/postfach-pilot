"""Tests for the letter endpoints and how letters affect their case."""

from datetime import date, timedelta
from typing import Any

from fastapi.testclient import TestClient


def create_case(client: TestClient, title: str = "Rundfunkbeitrag") -> int:
    """Create a case through the API and return its ID."""
    response = client.post("/api/cases", json={"title": title, "category": "Test"})
    assert response.status_code == 201
    return response.json()["id"]


def create_letter(client: TestClient, case_id: int, **details: Any) -> dict[str, Any]:
    """Create a letter through the API and return it."""
    data = {"case_id": case_id, "sender": "Beitragsservice", **details}
    response = client.post("/api/letters", json=data)
    assert response.status_code == 201
    return response.json()


def days_from_today(days: int) -> str:
    """Return a date relative to today in the format the API uses."""
    return (date.today() + timedelta(days=days)).isoformat()


def test_create_letter_with_all_details(client: TestClient) -> None:
    case_id = create_case(client)

    letter = create_letter(
        client,
        case_id,
        letter_type="Mahnung",
        letter_date="2026-10-15",
        reference_number="542 981 034",
        amount="63.00",
        deadline="2026-11-29",
    )

    assert letter["case_id"] == case_id
    assert letter["letter_type"] == "Mahnung"
    assert letter["reference_number"] == "542 981 034"
    assert letter["amount"] == "63.00"
    assert letter["deadline"] == "2026-11-29"


def test_create_letter_with_only_required_details(client: TestClient) -> None:
    """A letter doesn't have to include an amount or a deadline."""
    letter = create_letter(client, create_case(client))

    assert letter["amount"] is None
    assert letter["deadline"] is None


def test_create_letter_for_unknown_case_returns_404(client: TestClient) -> None:
    response = client.post(
        "/api/letters", json={"case_id": 999999, "sender": "Beitragsservice"}
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Case not found"


def test_create_letter_rejects_blank_sender(client: TestClient) -> None:
    response = client.post(
        "/api/letters", json={"case_id": create_case(client), "sender": "   "}
    )

    assert response.status_code == 422


def test_create_letter_rejects_negative_amount(client: TestClient) -> None:
    response = client.post(
        "/api/letters",
        json={"case_id": create_case(client), "sender": "Bank", "amount": "-5"},
    )

    assert response.status_code == 422


def test_create_letter_rejects_too_many_decimals(client: TestClient) -> None:
    response = client.post(
        "/api/letters",
        json={"case_id": create_case(client), "sender": "Bank", "amount": "1.234"},
    )

    assert response.status_code == 422


def test_create_letter_rejects_invalid_date(client: TestClient) -> None:
    response = client.post(
        "/api/letters",
        json={"case_id": create_case(client), "sender": "Bank", "deadline": "soon"},
    )

    assert response.status_code == 422


def test_get_letter(client: TestClient) -> None:
    letter = create_letter(client, create_case(client))

    response = client.get(f"/api/letters/{letter['id']}")

    assert response.status_code == 200
    assert response.json() == letter


def test_get_unknown_letter_returns_404(client: TestClient) -> None:
    response = client.get("/api/letters/999999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Letter not found"


def test_update_letter_keeps_other_fields(client: TestClient) -> None:
    """Correcting one detail leaves the others unchanged (F5)."""
    letter = create_letter(client, create_case(client), amount="63.00")

    response = client.patch(f"/api/letters/{letter['id']}", json={"amount": "70.50"})

    assert response.status_code == 200
    assert response.json()["amount"] == "70.50"
    assert response.json()["sender"] == "Beitragsservice"


def test_update_letter_can_clear_deadline(client: TestClient) -> None:
    """An optional detail can be removed if it was recognized by mistake."""
    letter = create_letter(client, create_case(client), deadline="2026-11-29")

    response = client.patch(f"/api/letters/{letter['id']}", json={"deadline": None})

    assert response.status_code == 200
    assert response.json()["deadline"] is None


def test_update_letter_rejects_null_sender(client: TestClient) -> None:
    letter = create_letter(client, create_case(client))

    response = client.patch(f"/api/letters/{letter['id']}", json={"sender": None})

    assert response.status_code == 422


def test_move_letter_to_another_case(client: TestClient) -> None:
    """The user can change which case a letter belongs to (F7)."""
    old_case_id = create_case(client, title="Old")
    new_case_id = create_case(client, title="New")
    letter = create_letter(client, old_case_id)

    response = client.patch(f"/api/letters/{letter['id']}", json={"case_id": new_case_id})

    assert response.status_code == 200
    assert client.get(f"/api/cases/{old_case_id}").json()["letter_count"] == 0
    assert client.get(f"/api/cases/{new_case_id}").json()["letter_count"] == 1


def test_move_letter_to_unknown_case_returns_404(client: TestClient) -> None:
    case_id = create_case(client)
    letter = create_letter(client, case_id)

    response = client.patch(f"/api/letters/{letter['id']}", json={"case_id": 999999})

    assert response.status_code == 404
    assert client.get(f"/api/letters/{letter['id']}").json()["case_id"] == case_id


def test_delete_letter(client: TestClient) -> None:
    letter = create_letter(client, create_case(client))

    response = client.delete(f"/api/letters/{letter['id']}")

    assert response.status_code == 204
    assert client.get(f"/api/letters/{letter['id']}").status_code == 404


def test_delete_unknown_letter_returns_404(client: TestClient) -> None:
    response = client.delete("/api/letters/999999")

    assert response.status_code == 404


def test_letter_deadline_updates_case_summary(client: TestClient) -> None:
    """A case's values are calculated from its letters."""
    case_id = create_case(client)
    deadline = days_from_today(3)
    create_letter(client, case_id, deadline=deadline)

    case = client.get(f"/api/cases/{case_id}").json()

    assert case["letter_count"] == 1
    assert case["next_deadline"] == deadline
    assert case["is_urgent"] is True
    assert len(case["letters"]) == 1


def test_deleting_case_deletes_its_letters(client: TestClient) -> None:
    case_id = create_case(client)
    letter = create_letter(client, case_id)

    client.delete(f"/api/cases/{case_id}")

    assert client.get(f"/api/letters/{letter['id']}").status_code == 404


def test_cases_are_sorted_by_next_deadline(client: TestClient) -> None:
    """The soonest deadline comes first, and cases without one come last."""
    create_case(client, title="No deadline")
    later = create_case(client, title="Later")
    sooner = create_case(client, title="Sooner")
    create_letter(client, later, deadline=days_from_today(30))
    create_letter(client, sooner, deadline=days_from_today(5))

    cases = client.get("/api/cases").json()

    assert [case["title"] for case in cases] == ["Sooner", "Later", "No deadline"]