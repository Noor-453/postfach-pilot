"""Tests for the dashboard endpoint."""

from datetime import date, timedelta

from fastapi.testclient import TestClient


def create_case(
    client: TestClient,
    title: str = "Test",
    status: str = "open",
    deadline_in_days: int | None = None,
) -> None:
    """Create a case with a chosen status and, optionally, a letter with a deadline."""
    case = client.post("/api/cases", json={"title": title, "category": "Test"}).json()

    if deadline_in_days is not None:
        deadline = date.today() + timedelta(days=deadline_in_days)
        client.post(
            "/api/letters",
            json={
                "case_id": case["id"],
                "sender": "Test",
                "deadline": deadline.isoformat(),
            },
        )

    client.patch(f"/api/cases/{case['id']}", json={"status": status})


def test_dashboard_starts_empty(client: TestClient) -> None:
    response = client.get("/api/dashboard")

    assert response.status_code == 200
    assert response.json() == {
        "total_cases": 0,
        "urgent": 0,
        "open": 0,
        "waiting": 0,
        "done": 0,
        "open_cases": [],
    }


def test_each_case_is_counted_once(client: TestClient) -> None:
    """The four counts add up to the total."""
    create_case(client, title="Rundfunkbeitrag", deadline_in_days=4)
    create_case(client, title="TK Nachweis", deadline_in_days=21)
    create_case(client, title="Aufenthaltstitel", status="waiting")
    create_case(client, title="Bank", status="done")

    dashboard = client.get("/api/dashboard").json()

    assert dashboard["total_cases"] == 4
    assert dashboard["urgent"] == 1
    assert dashboard["open"] == 1
    assert dashboard["waiting"] == 1
    assert dashboard["done"] == 1


def test_waiting_case_with_close_deadline_counts_as_urgent(client: TestClient) -> None:
    create_case(client, status="waiting", deadline_in_days=3)

    dashboard = client.get("/api/dashboard").json()

    assert dashboard["urgent"] == 1
    assert dashboard["waiting"] == 0


def test_missed_deadline_counts_as_urgent(client: TestClient) -> None:
    create_case(client, deadline_in_days=-1)

    dashboard = client.get("/api/dashboard").json()

    assert dashboard["urgent"] == 1
    assert dashboard["open"] == 0


def test_finished_case_counts_as_done_and_leaves_the_list(client: TestClient) -> None:
    """Marking a case as done clears even a missed deadline."""
    create_case(client, status="done", deadline_in_days=-1)

    dashboard = client.get("/api/dashboard").json()

    assert dashboard["done"] == 1
    assert dashboard["urgent"] == 0
    assert dashboard["open_cases"] == []


def test_open_cases_are_sorted_by_next_deadline(client: TestClient) -> None:
    """The soonest deadline comes first, and cases without one come last."""
    create_case(client, title="No deadline")
    create_case(client, title="Later", deadline_in_days=30)
    create_case(client, title="Sooner", deadline_in_days=5)
    create_case(client, title="Finished", status="done")

    dashboard = client.get("/api/dashboard").json()

    titles = [case["title"] for case in dashboard["open_cases"]]
    assert titles == ["Sooner", "Later", "No deadline"]

def test_dashboard_cases_show_the_open_amount(client) -> None:
    case_id = client.post("/api/cases", json={"title": "Rundfunk", "category": "Test"}).json()["id"]
    client.post("/api/letters", json={"case_id": case_id, "sender": "Beitragsservice", "amount": "55.08"})

    open_cases = client.get("/api/dashboard").json()["open_cases"]

    assert open_cases[0]["open_amount"] == "55.08"