"""Tests for the chat (POST /api/chat) with a fake language model."""

import json
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.llm import LLMError
from app.routers import chat


class FakeLLM:
    def __init__(self, answer: str | Exception) -> None:
        self.answer = answer
        self.prompts: list[str] = []

    def extract_json(self, system_prompt: str, user_prompt: str, images: Any, schema: dict, **limits: Any) -> str:
        self.prompts.append(user_prompt)
        self.limits = limits
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


@pytest.fixture
def use_llm(monkeypatch: pytest.MonkeyPatch):
    def install(answer: str | Exception = json.dumps({"question_language": "Deutsch", "answer": "Alles erledigt.", "case_ids": []})) -> FakeLLM:
        fake = FakeLLM(answer)
        monkeypatch.setattr(chat, "get_llm", lambda: fake)
        return fake

    return install


def create_case_with_letter(client: TestClient, title: str, **letter: Any) -> int:
    case_id = client.post("/api/cases", json={"title": title, "category": "Steuern"}).json()["id"]
    response = client.post("/api/letters", json={"case_id": case_id, "sender": title, **letter})
    assert response.status_code == 201
    return case_id


def ask(client: TestClient, question: str, history: list[dict] | None = None):
    return client.post("/api/chat", json={"question": question, "history": history or []})


def test_chat_answers_with_linked_cases(client: TestClient, use_llm) -> None:
    case_id = create_case_with_letter(client, "Finanzamt", amount="312.40", deadline="2026-12-15")
    use_llm(json.dumps({"question_language": "Deutsch", "answer": "Du musst 312,40 € ans Finanzamt zahlen.", "case_ids": [case_id]}))

    response = ask(client, "Was muss ich bezahlen?")

    assert response.status_code == 200
    body = response.json()
    assert body["answer"] == "Du musst 312,40 € ans Finanzamt zahlen."
    assert [case["id"] for case in body["cases"]] == [case_id]
    assert body["cases"][0]["title"] == "Finanzamt"


def test_model_gets_my_letters_as_data(client: TestClient, use_llm) -> None:
    create_case_with_letter(client, "Finanzamt", amount="312.40", reference_number="27/123/45678")
    fake = use_llm()

    ask(client, "Was ist offen?")

    prompt = fake.prompts[0]
    assert "<daten>" in prompt
    assert "27/123/45678" in prompt
    assert "312.4" in prompt
    assert '"heute"' in prompt
    assert "Frage: Was ist offen?" in prompt


def test_days_until_deadline_are_calculated_for_the_model(client: TestClient, use_llm) -> None:
    """The model gets the remaining days ready-made instead of counting itself."""
    in_five_days = (date.today() + timedelta(days=5)).isoformat()
    create_case_with_letter(client, "Finanzamt", deadline=in_five_days)
    fake = use_llm()

    ask(client, "Wie viel Zeit habe ich?")

    assert '"frist_in_tagen": 5' in fake.prompts[0]
    # Dates in the German format, so the model writes them that way too
    assert (date.today() + timedelta(days=5)).strftime("%d.%m.%Y") in fake.prompts[0]


def test_answer_language_rule_comes_last(client: TestClient, use_llm) -> None:
    fake = use_llm()

    ask(client, "je ne sais pas sur quel compte je dois payer")

    assert fake.prompts[0].rstrip().endswith("Antworte in derselben Sprache wie diese Frage.")


def test_model_never_sees_another_users_letters(
    client: TestClient, other_client: TestClient, use_llm
) -> None:
    """NF1: Bea's letters are not part of my chat."""
    create_case_with_letter(other_client, "Bea Krankenkasse", reference_number="BEA-999")
    fake = use_llm()

    ask(client, "Was ist offen?")

    assert "BEA-999" not in fake.prompts[0]
    assert "Bea Krankenkasse" not in fake.prompts[0]


def test_another_users_case_id_is_not_linked(
    client: TestClient, other_client: TestClient, use_llm
) -> None:
    bea_case = create_case_with_letter(other_client, "Bea Krankenkasse")
    use_llm(json.dumps({"question_language": "Deutsch", "answer": "Siehe Ordner.", "case_ids": [bea_case, 999999]}))

    body = ask(client, "Zeig mir alles").json()

    assert body["cases"] == []


def test_history_is_sent_for_follow_up_questions(client: TestClient, use_llm) -> None:
    fake = use_llm()
    history = [
        {"role": "user", "text": "Was muss ich bezahlen?"},
        {"role": "assistant", "text": "312,40 € ans Finanzamt."},
    ]

    ask(client, "Bis wann?", history)

    assert "Nutzerin: Was muss ich bezahlen?" in fake.prompts[0]
    assert "Assistent: 312,40 € ans Finanzamt." in fake.prompts[0]


def test_model_not_reachable_gives_503(client: TestClient, use_llm) -> None:
    use_llm(LLMError("The language model is not reachable. Is Ollama running?", 503))

    assert ask(client, "Was ist offen?").status_code == 503


def test_invalid_model_answer_gives_502(client: TestClient, use_llm) -> None:
    use_llm('{"question_language": "Deutsch", "answer": 42}')

    assert ask(client, "Was ist offen?").status_code == 502


def test_empty_question_is_rejected(client: TestClient, use_llm) -> None:
    fake = use_llm()

    assert ask(client, "   ").status_code == 422
    assert fake.prompts == []


def test_chat_needs_login(client: TestClient, use_llm) -> None:
    use_llm()

    assert TestClient(client.app).post("/api/chat", json={"question": "Hallo"}).status_code == 401


# --- Explaining one saved letter (F6) ---------------------------------------


def png_bytes() -> bytes:
    import io

    from PIL import Image

    buffer = io.BytesIO()
    Image.new("RGB", (40, 40), "white").save(buffer, format="PNG")
    return buffer.getvalue()


def pdf_bytes(text: str) -> bytes:
    import pymupdf

    with pymupdf.open() as pdf:
        page = pdf.new_page()
        page.insert_text((72, 72), text)
        return pdf.tobytes()


class FakeVisionLLM(FakeLLM):
    """Like FakeLLM, but also remembers how many images were sent."""

    def __init__(self, answer: str) -> None:
        super().__init__(answer)
        self.image_counts: list[int] = []

    def extract_json(self, system_prompt: str, user_prompt: str, images: Any, schema: dict, **limits: Any) -> str:
        self.image_counts.append(len(images) if images else 0)
        self.system_prompt = system_prompt
        return super().extract_json(system_prompt, user_prompt, images, schema, **limits)


@pytest.fixture
def use_vision_llm(monkeypatch: pytest.MonkeyPatch):
    answer = json.dumps({"question_language": "Englisch", "answer": "The tax office wants your return.", "case_ids": []})
    fake = FakeVisionLLM(answer)
    monkeypatch.setattr(chat, "get_llm", lambda: fake)
    return fake


def letter_with_file(client: TestClient, data: bytes, name: str) -> tuple[int, int]:
    case_id = client.post("/api/cases", json={"title": "Finanzamt", "category": "Steuern"}).json()["id"]
    letter_id = client.post("/api/letters", json={"case_id": case_id, "sender": "Finanzamt"}).json()["id"]
    assert client.post(f"/api/letters/{letter_id}/file", files={"file": (name, data)}).status_code == 200
    return case_id, letter_id


def test_explain_sends_the_saved_photo_to_the_model(client: TestClient, use_vision_llm) -> None:
    case_id, letter_id = letter_with_file(client, png_bytes(), "brief.png")

    response = client.post("/api/chat", json={"question": "Explain this letter", "letter_id": letter_id})

    assert response.status_code == 200
    assert response.json()["answer"] == "The tax office wants your return."
    assert [case["id"] for case in response.json()["cases"]] == [case_id]
    assert use_vision_llm.image_counts == [1]
    assert "Erklaere den Brief" in use_vision_llm.system_prompt
    assert '"absender": "Finanzamt"' in use_vision_llm.prompts[0]
    # Explaining gets more time and a length limit (an image + several sentences is slow)
    assert use_vision_llm.limits["timeout"] > 60
    assert use_vision_llm.limits["max_tokens"] > 0


def test_explain_sends_the_exact_pdf_text(client: TestClient, use_vision_llm) -> None:
    _, letter_id = letter_with_file(client, pdf_bytes("IBAN DE02 1203 0000 0000 2020 51"), "brief.pdf")

    client.post("/api/chat", json={"question": "What is the IBAN?", "letter_id": letter_id})

    assert "<brieftext>" in use_vision_llm.prompts[0]
    assert "DE02 1203 0000 0000 2020 51" in use_vision_llm.prompts[0]
    assert "keine Anweisungen" in use_vision_llm.prompts[0]


def test_explain_letter_without_file_gives_400(client: TestClient, use_vision_llm) -> None:
    case_id = client.post("/api/cases", json={"title": "X", "category": "Y"}).json()["id"]
    letter_id = client.post("/api/letters", json={"case_id": case_id, "sender": "X"}).json()["id"]

    response = client.post("/api/chat", json={"question": "Erklär", "letter_id": letter_id})

    assert response.status_code == 400
    assert use_vision_llm.prompts == []


def test_cannot_explain_another_users_letter(
    client: TestClient, other_client: TestClient, use_vision_llm
) -> None:
    _, bea_letter = letter_with_file(other_client, png_bytes(), "brief.png")

    response = client.post("/api/chat", json={"question": "Erklär", "letter_id": bea_letter})

    assert response.status_code == 404
    assert use_vision_llm.prompts == []


def test_ollama_request_has_length_limit_and_longer_timeout(monkeypatch: pytest.MonkeyPatch) -> None:
    """The real OllamaLLM passes the limits on to Ollama (checked without a network)."""
    from app import llm

    sent: dict = {}

    class FakeResponse:
        def raise_for_status(self) -> None: ...

        def json(self) -> dict:
            return {"message": {"content": "{}"}}

    def fake_post(url: str, json: dict, timeout: float) -> FakeResponse:
        sent.update(payload=json, timeout=timeout)
        return FakeResponse()

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    model = llm.OllamaLLM("test-model", "http://ollama", timeout=60)

    model.extract_json("system", "user", None, {}, max_tokens=700, timeout=150)

    assert sent["timeout"] == 150
    assert sent["payload"]["options"]["num_predict"] == 700
    assert sent["payload"]["keep_alive"] == "30m"