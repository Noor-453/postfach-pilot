"""Tests for uploading, downloading and deleting letter files."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from httpx import Response

# The first bytes make these count as real files of each type.
PDF = b"%PDF-1.7 test letter"
JPEG = b"\xff\xd8\xff test letter"
PNG = b"\x89PNG\r\n\x1a\n test letter"


def create_letter(client: TestClient) -> int:
    """Create a case with one letter and return the letter's ID."""
    case = client.post("/api/cases", json={"title": "Test", "category": "Test"})
    letter = client.post(
        "/api/letters", json={"case_id": case.json()["id"], "sender": "Bank"}
    )
    return letter.json()["id"]


def upload(
    client: TestClient, letter_id: int, content: bytes, name: str = "brief.pdf"
) -> Response:
    """Upload a file the way a browser does."""
    return client.post(f"/api/letters/{letter_id}/file", files={"file": (name, content)})


def stored_files(folder: Path) -> list[Path]:
    """List the files saved in the test's upload folder."""
    return list(folder.iterdir())


@pytest.mark.parametrize(
    ("content", "extension", "media_type"),
    [
        (PDF, ".pdf", "application/pdf"),
        (JPEG, ".jpg", "image/jpeg"),
        (PNG, ".png", "image/png"),
    ],
)
def test_upload_and_download_each_file_type(
    client: TestClient, tmp_path: Path, content: bytes, extension: str, media_type: str
) -> None:
    """Each allowed type is saved and comes back unchanged."""
    letter_id = create_letter(client)

    response = upload(client, letter_id, content)

    assert response.status_code == 200
    assert response.json()["has_file"] is True
    assert stored_files(tmp_path)[0].suffix == extension

    download = client.get(f"/api/letters/{letter_id}/file")
    assert download.content == content
    assert download.headers["content-type"] == media_type


def test_new_letter_has_no_file(client: TestClient) -> None:
    letter_id = create_letter(client)

    assert client.get(f"/api/letters/{letter_id}").json()["has_file"] is False


def test_file_path_stays_private(client: TestClient) -> None:
    """The API reports that a file exists, but not where it's stored."""
    letter_id = create_letter(client)

    response = upload(client, letter_id, PDF)

    assert "file_path" not in response.json()


def test_user_filename_is_not_used(client: TestClient, tmp_path: Path) -> None:
    """A filename can't place a file outside the upload folder."""
    letter_id = create_letter(client)

    response = upload(client, letter_id, PDF, name="../../evil.pdf")

    assert response.status_code == 200
    assert "evil" not in stored_files(tmp_path)[0].name


def test_renamed_file_is_rejected(client: TestClient, tmp_path: Path) -> None:
    """The contents decide the file type, not the name."""
    letter_id = create_letter(client)

    response = upload(client, letter_id, b"MZ not really a pdf", name="brief.pdf")

    assert response.status_code == 415
    assert stored_files(tmp_path) == []


def test_empty_file_is_rejected(client: TestClient, tmp_path: Path) -> None:
    letter_id = create_letter(client)

    response = upload(client, letter_id, b"")

    assert response.status_code == 415
    assert stored_files(tmp_path) == []


def test_too_large_file_is_rejected_and_not_kept(
    client: TestClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A lower limit tests this rule without creating a 15 MB file."""
    monkeypatch.setattr("app.storage.MAX_FILE_SIZE", 10)
    letter_id = create_letter(client)

    response = upload(client, letter_id, PDF)

    assert response.status_code == 413
    assert stored_files(tmp_path) == []


def test_rejected_upload_keeps_existing_file(client: TestClient) -> None:
    letter_id = create_letter(client)
    upload(client, letter_id, PDF)

    response = upload(client, letter_id, b"not an allowed file")

    assert response.status_code == 415
    assert client.get(f"/api/letters/{letter_id}/file").content == PDF


def test_new_upload_replaces_old_file(client: TestClient, tmp_path: Path) -> None:
    letter_id = create_letter(client)
    upload(client, letter_id, PDF)

    upload(client, letter_id, PNG)

    assert len(stored_files(tmp_path)) == 1
    assert client.get(f"/api/letters/{letter_id}/file").content == PNG


def test_upload_for_unknown_letter_returns_404(client: TestClient) -> None:
    assert upload(client, 999999, PDF).status_code == 404


def test_download_without_file_returns_404(client: TestClient) -> None:
    letter_id = create_letter(client)

    response = client.get(f"/api/letters/{letter_id}/file")

    assert response.status_code == 404
    assert response.json()["detail"] == "Letter has no file"


def test_download_missing_stored_file_returns_404(
    client: TestClient, tmp_path: Path
) -> None:
    """A file lost from storage gives a clear error instead of a crash."""
    letter_id = create_letter(client)
    upload(client, letter_id, PDF)
    stored_files(tmp_path)[0].unlink()

    response = client.get(f"/api/letters/{letter_id}/file")

    assert response.status_code == 404
    assert response.json()["detail"] == "File not found"


def test_deleting_letter_deletes_its_file(client: TestClient, tmp_path: Path) -> None:
    letter_id = create_letter(client)
    upload(client, letter_id, PDF)

    client.delete(f"/api/letters/{letter_id}")

    assert stored_files(tmp_path) == []


def test_deleting_case_deletes_its_files(client: TestClient, tmp_path: Path) -> None:
    letter_id = create_letter(client)
    upload(client, letter_id, PDF)
    case_id = client.get(f"/api/letters/{letter_id}").json()["case_id"]

    client.delete(f"/api/cases/{case_id}")

    assert stored_files(tmp_path) == []