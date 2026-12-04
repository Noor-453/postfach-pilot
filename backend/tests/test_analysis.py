"""Tests for POST /api/letters/analyze with a fake language model.

The real model (Ollama) is slow and not available in automatic tests, so every
test replaces it with FakeLLM. FakeLLM returns a prepared answer or raises the
same errors as the real one. That way the tests check OUR code: error handling
(503/504/502), validation of the model's answer, sorting into folders (F7),
the duplicate warning and that nothing is saved (NF2).
How well the real model reads letters is checked by scripts/acceptance_test.py.
"""

import io
import json
from typing import Any

import pymupdf
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app import case_matching, letter_analysis
from app.llm import LLMError

# A typical answer of the model for a letter from the Finanzamt
LETTER = {
    "is_official_letter": True,
    "sender": "Finanzamt Neukölln",
    "letter_date": "2026-11-20",
    "reference_number": "27/123/45678",
    "other_references": [],
    "amount": 312.40,
    "deadline": "2026-12-15",
    "deadline_note": None,
    "letter_type": "Bescheid",
    "category": "Steuern",
    "case_title": "Finanzamt",
}


class FakeLLM:
    """Stands in for OllamaLLM. Remembers every call, so tests can look at the prompts."""

    def __init__(
        self,
        letter_answer: str | Exception = json.dumps(LETTER),
        match_answer: str | Exception = json.dumps({"case_id": None, "reason": "Kein passender Ordner"}),
    ) -> None:
        self.letter_answer = letter_answer
        self.match_answer = match_answer
        self.calls: list[dict[str, Any]] = []

    def extract_json(
        self, system_prompt: str, user_prompt: str, images: list[str] | None, schema: dict
    ) -> str:
        image_count = len(images) if images else 0
        self.calls.append({"user_prompt": user_prompt, "has_image": image_count > 0, "images": image_count})
        # Reading the letter sends images; sorting into a folder sends only text
        answer = self.letter_answer if image_count > 0 else self.match_answer
        if isinstance(answer, Exception):
            raise answer
        return answer


@pytest.fixture
def use_llm(monkeypatch: pytest.MonkeyPatch):
    """Install a FakeLLM instead of Ollama: use_llm(letter_answer=..., match_answer=...)."""

    def install(**answers: Any) -> FakeLLM:
        fake = FakeLLM(**answers)
        monkeypatch.setattr(letter_analysis, "get_llm", lambda: fake)
        monkeypatch.setattr(case_matching, "get_llm", lambda: fake)
        return fake

    return install


def png_bytes() -> bytes:
    """A small white image, like a photo of a letter."""
    buffer = io.BytesIO()
    Image.new("RGB", (60, 80), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def pdf_bytes(*page_texts: str) -> bytes:
    """A PDF with one page per text, like a letter downloaded from a portal.

    An empty text gives a page without a text layer, like a scan.
    """
    with pymupdf.open() as pdf:
        for text in page_texts:
            page = pdf.new_page()
            if text:
                page.insert_text((72, 72), text)
        return pdf.tobytes()


def analyze(client: TestClient, data: bytes, name: str = "brief.png"):
    return client.post("/api/letters/analyze", files={"file": (name, data)})


def create_case_with_letter(client: TestClient, title: str, **letter: Any) -> int:
    case_id = client.post("/api/cases", json={"title": title, "category": "Steuern"}).json()["id"]
    response = client.post("/api/letters", json={"case_id": case_id, "sender": "Finanzamt", **letter})
    assert response.status_code == 201
    return case_id


# --- Reading a letter -----------------------------------------------------


def test_analyze_returns_the_recognized_details(client: TestClient, use_llm) -> None:
    use_llm()

    response = analyze(client, png_bytes())

    assert response.status_code == 200
    body = response.json()
    assert body["sender"] == "Finanzamt Neukölln"
    assert body["letter_date"] == "2026-11-20"
    assert body["amount"] == 312.40
    assert body["deadline"] == "2026-12-15"
    assert body["letter_type"] == "Bescheid"
    assert body["suggested_case"] is None  # no folders yet
    assert body["duplicate"] is None


def test_analyze_saves_nothing(client: TestClient, use_llm) -> None:
    """NF2: the user checks the result first; only "Speichern" creates a letter."""
    use_llm()

    analyze(client, png_bytes())

    assert client.get("/api/cases").json() == []


def test_pdf_text_is_sent_to_the_model_as_data(client: TestClient, use_llm) -> None:
    """Digits come from the PDF text, marked as data and not as instructions (NF4)."""
    fake = use_llm()

    response = analyze(client, pdf_bytes("Steuernummer 27/123/45678"), name="brief.pdf")

    assert response.status_code == 200
    prompt = fake.calls[0]["user_prompt"]
    assert "<brieftext>" in prompt
    assert "27/123/45678" in prompt
    assert fake.calls[0]["has_image"]  # the page is also sent as an image


def test_text_of_all_pages_is_sent(client: TestClient, use_llm) -> None:
    """The amount and the deadline can be on page 2 of a letter."""
    fake = use_llm()

    data = pdf_bytes("Finanzamt Neukoelln, Bescheid", "Zu zahlen: 312,40 EUR bis 15.12.2026")
    response = analyze(client, data, name="brief.pdf")

    assert response.status_code == 200
    prompt = fake.calls[0]["user_prompt"]
    assert "--- Seite 1 ---" in prompt
    assert "--- Seite 2 ---" in prompt
    assert "312,40 EUR" in prompt
    # With a text layer, page 1 as an image is enough (keeps the analysis fast)
    assert fake.calls[0]["images"] == 1


def test_scanned_pdf_sends_every_page_as_image(client: TestClient, use_llm) -> None:
    """A scan has no text, so the model needs to see every page."""
    fake = use_llm()

    response = analyze(client, pdf_bytes("", "", ""), name="scan.pdf")

    assert response.status_code == 200
    assert fake.calls[0]["images"] == 3
    assert "<brieftext>" not in fake.calls[0]["user_prompt"]


def test_only_the_first_three_pages_are_read(client: TestClient, use_llm) -> None:
    fake = use_llm()

    data = pdf_bytes("Seite eins", "Seite zwei", "Seite drei", "Seite vier mit AGB")
    analyze(client, data, name="lang.pdf")

    prompt = fake.calls[0]["user_prompt"]
    assert "Seite drei" in prompt
    assert "Seite vier mit AGB" not in prompt


def test_broken_pdf_gives_400(client: TestClient, use_llm) -> None:
    fake = use_llm()

    assert analyze(client, b"%PDF-1.7 kaputt", name="brief.pdf").status_code == 400
    assert fake.calls == []


# --- Errors of the model --------------------------------------------------


def test_model_not_reachable_gives_503(client: TestClient, use_llm) -> None:
    use_llm(letter_answer=LLMError("The language model is not reachable. Is Ollama running?", 503))

    response = analyze(client, png_bytes())

    assert response.status_code == 503
    assert "Ollama" in response.json()["detail"]


def test_model_too_slow_gives_504(client: TestClient, use_llm) -> None:
    use_llm(letter_answer=LLMError("The language model did not answer within 120 s.", 504))

    assert analyze(client, png_bytes()).status_code == 504


def test_broken_json_gives_502(client: TestClient, use_llm) -> None:
    use_llm(letter_answer='{"sender": "Finanzamt", ')

    response = analyze(client, png_bytes())

    assert response.status_code == 502


def test_answer_with_missing_field_gives_502(client: TestClient, use_llm) -> None:
    incomplete = {key: value for key, value in LETTER.items() if key != "sender"}
    use_llm(letter_answer=json.dumps(incomplete))

    assert analyze(client, png_bytes()).status_code == 502


def test_unknown_letter_type_gives_502(client: TestClient, use_llm) -> None:
    """The model may only use the letter types from the list (validation, not trust)."""
    use_llm(letter_answer=json.dumps({**LETTER, "letter_type": "Liebesbrief"}))

    assert analyze(client, png_bytes()).status_code == 502


def test_impossible_date_gives_502(client: TestClient, use_llm) -> None:
    use_llm(letter_answer=json.dumps({**LETTER, "deadline": "2026-02-30"}))

    assert analyze(client, png_bytes()).status_code == 502


def test_private_letter_is_rejected(client: TestClient, use_llm) -> None:
    """F3: private post or advertising is not processed."""
    use_llm(letter_answer=json.dumps({**LETTER, "is_official_letter": False}))

    assert analyze(client, png_bytes()).status_code == 422


# --- Checks before the model is asked -------------------------------------


def test_empty_file_gives_400(client: TestClient, use_llm) -> None:
    fake = use_llm()

    assert analyze(client, b"").status_code == 400
    assert fake.calls == []


def test_wrong_file_type_gives_415(client: TestClient, use_llm) -> None:
    fake = use_llm()

    assert analyze(client, b"just some text", name="brief.txt").status_code == 415
    assert fake.calls == []


def test_unreadable_image_gives_400(client: TestClient, use_llm) -> None:
    """Starts like a PNG, but the rest is broken."""
    fake = use_llm()

    assert analyze(client, b"\x89PNG\r\n\x1a\n" + b"broken").status_code == 400
    assert fake.calls == []


def test_analyze_needs_login(client: TestClient, use_llm) -> None:
    fake = use_llm()
    anonymous = TestClient(client.app)

    assert analyze(anonymous, png_bytes()).status_code == 401
    assert fake.calls == []


# --- Sorting into a folder (F7) -------------------------------------------


def test_same_reference_number_suggests_that_folder(client: TestClient, use_llm) -> None:
    """Step 1: same number (spaces don't matter) -> that folder, without asking the model."""
    case_id = create_case_with_letter(client, "Finanzamt", reference_number="27 / 123 / 45678")
    fake = use_llm()

    body = analyze(client, png_bytes()).json()

    assert body["suggested_case"]["case_id"] == case_id
    assert body["suggested_case"]["reason"].startswith("Gleiche Nummer")
    assert len(fake.calls) == 1  # only reading, no second call for sorting


def test_model_suggests_a_folder_when_no_number_matches(client: TestClient, use_llm) -> None:
    """Step 2: the model compares the letter with the user's folders."""
    case_id = create_case_with_letter(client, "Steuern", reference_number="99/999/99999")
    fake = use_llm(match_answer=json.dumps({"case_id": case_id, "reason": "Gleiche Stelle: Finanzamt"}))

    body = analyze(client, png_bytes()).json()

    assert body["suggested_case"] == {
        "case_id": case_id,
        "case_title": "Steuern",
        "reason": "Gleiche Stelle: Finanzamt",
    }
    assert len(fake.calls) == 2
    assert '"title": "Steuern"' in fake.calls[1]["user_prompt"]


def test_model_answer_with_unknown_folder_is_ignored(client: TestClient, use_llm) -> None:
    """The model must not invent a folder: an id that doesn't exist gives no suggestion."""
    create_case_with_letter(client, "Steuern")
    use_llm(match_answer=json.dumps({"case_id": 999999, "reason": "Erfunden"}))

    body = analyze(client, png_bytes()).json()

    assert body["suggested_case"] is None


def test_model_cannot_suggest_another_users_folder(
    client: TestClient, other_client: TestClient, use_llm
) -> None:
    """NF1: even if the model names Bea's folder, it is not suggested to me."""
    bea_case = create_case_with_letter(other_client, "Finanzamt", reference_number="27/123/45678")
    fake = use_llm(match_answer=json.dumps({"case_id": bea_case, "reason": "Gleiche Stelle"}))

    body = analyze(client, png_bytes()).json()

    assert body["suggested_case"] is None
    assert len(fake.calls) == 1  # I have no folders, so the model isn't even asked


def test_failed_sorting_still_returns_the_details(client: TestClient, use_llm) -> None:
    """Sorting is only a suggestion: if it fails, the user still gets the read details."""
    create_case_with_letter(client, "Steuern")
    use_llm(match_answer=LLMError("The language model did not answer within 120 s.", 504))

    response = analyze(client, png_bytes())

    assert response.status_code == 200
    assert response.json()["sender"] == "Finanzamt Neukölln"
    assert response.json()["suggested_case"] is None


def test_broken_sorting_answer_is_ignored(client: TestClient, use_llm) -> None:
    create_case_with_letter(client, "Steuern")
    use_llm(match_answer="kein json")

    response = analyze(client, png_bytes())

    assert response.status_code == 200
    assert response.json()["suggested_case"] is None


# --- Duplicate warning ----------------------------------------------------


def saved_like_the_letter(**changes: Any) -> dict[str, Any]:
    """The fields of LETTER as they are saved when the user clicks "Speichern"."""
    saved = {
        "reference_number": LETTER["reference_number"],
        "letter_date": LETTER["letter_date"],
        "letter_type": LETTER["letter_type"],
        "amount": "312.40",
        "deadline": LETTER["deadline"],
    }
    return {**saved, **changes}


def test_same_letter_again_gives_a_duplicate_warning(client: TestClient, use_llm) -> None:
    case_id = create_case_with_letter(client, "Finanzamt", **saved_like_the_letter())
    use_llm()

    body = analyze(client, png_bytes()).json()

    assert body["duplicate"]["case_id"] == case_id
    assert body["duplicate"]["case_title"] == "Finanzamt"


def test_number_with_one_wrong_digit_is_still_a_duplicate(client: TestClient, use_llm) -> None:
    """An earlier reading error must not hide the duplicate (similarity >= 0.85)."""
    create_case_with_letter(client, "Finanzamt", **saved_like_the_letter(reference_number="27/123/45670"))
    use_llm()

    assert analyze(client, png_bytes()).json()["duplicate"] is not None


def test_second_letter_on_the_same_day_is_not_a_duplicate(client: TestClient, use_llm) -> None:
    """Same number and date, but a different amount: a new letter, not the same one."""
    create_case_with_letter(client, "Finanzamt", **saved_like_the_letter(amount="50.00"))
    use_llm()

    assert analyze(client, png_bytes()).json()["duplicate"] is None


def test_another_users_letter_is_not_a_duplicate(
    client: TestClient, other_client: TestClient, use_llm
) -> None:
    """NF1: Bea's saved letter does not count as a duplicate for me."""
    create_case_with_letter(other_client, "Finanzamt", **saved_like_the_letter())
    use_llm()

    assert analyze(client, png_bytes()).json()["duplicate"] is None