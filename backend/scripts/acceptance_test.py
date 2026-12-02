"""Abnahmetest fuer das Lesen von Briefen (Postfach Pilot, Meilenstein 2).

Schickt jeden Testbrief an Ollama, erzwingt die Antwort per JSON-Schema
(Structured Output) und vergleicht sie mit den Sollwerten aus expected.json.

Start (im Ordner backend, .venv aktiv, Ollama-App laeuft, Unity geschlossen):
    python -m scripts.acceptance_test
"""

import json
import sys
import time
from datetime import date, datetime
from pathlib import Path

import httpx
from pydantic import ValidationError

# Schema, Prompt und Bildvorbereitung kommen aus der App selbst:
# So prueft der Test genau das, was der Analyse-Endpoint benutzt.
from app.letter_analysis import (
    MAX_SIDE,
    SYSTEM_PROMPT,
    USER_PROMPT,
    LetterExtraction,
    prepare_image,
)

# ---------------------------------------------------------------------------
# Einstellungen
# ---------------------------------------------------------------------------
TESTBRIEFE = Path.home() / "Documents" / "testbriefe"
OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3-vl:8b-instruct"
TIMEOUT_S = 120          # danach gilt ein Aufruf als gescheitert

# Abnahmekriterien (festgelegt am 23.11.)
MIN_FIELDS = 22          # von 25
MIN_TYPES = 4            # von 5
TARGET_S = 10
LIMIT_S = 20

SCORED = ["sender", "letter_date", "reference_number", "amount", "deadline"]


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------
def ask_model(client: httpx.Client, image_b64: str) -> str:
    """Einen Brief an Ollama schicken und den rohen Antworttext zurueckgeben."""
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_PROMPT, "images": [image_b64]},
        ],
        "format": LetterExtraction.model_json_schema(),   # Structured Output
        "stream": False,
        "options": {"temperature": 0, "num_ctx": 8192},
        "keep_alive": "10m",
    }
    response = client.post(OLLAMA_URL, json=payload)
    response.raise_for_status()
    return response.json()["message"]["content"]


def warm_up(client: httpx.Client) -> None:
    """Modell einmal laden, damit die Ladezeit nicht in die Messung faellt."""
    client.post(OLLAMA_URL, json={
        "model": MODEL,
        "messages": [{"role": "user", "content": "ok"}],
        "stream": False,
        "options": {"num_predict": 1},
        "keep_alive": "10m",
    }).raise_for_status()


def norm_ref(value: str | None) -> str | None:
    return "".join(value.split()).casefold() if value else None


def iso(value: date | None) -> str | None:
    return value.isoformat() if value else None


def compare(expected: dict, got: LetterExtraction) -> dict[str, str]:
    """Pro Feld: ok / falsch / fehlt / ERFUNDEN."""
    result: dict[str, str] = {}

    sender = got.sender.casefold()
    result["sender"] = "ok" if any(k.casefold() in sender for k in expected["sender_keywords"]) else "falsch"
    result["letter_date"] = "ok" if iso(got.letter_date) == expected["letter_date"] else "falsch"
    result["reference_number"] = (
        "ok" if norm_ref(got.reference_number) == norm_ref(expected["reference_number"]) else "falsch"
    )

    # Betrag und Frist: hier unterscheiden wir fehlt / falsch / erfunden
    pairs = {
        "amount": (expected["amount"], got.amount),
        "deadline": (expected["deadline"], iso(got.deadline)),
    }
    for field, (want, have) in pairs.items():
        if want is None and have is None:
            result[field] = "ok"
        elif want is None:
            result[field] = "ERFUNDEN"
        elif have is None:
            result[field] = "fehlt"
        elif field == "amount" and abs(float(want) - float(have)) < 0.005:
            result[field] = "ok"
        elif field == "deadline" and want == have:
            result[field] = "ok"
        else:
            result[field] = "FALSCH"

    result["letter_type"] = "ok" if got.letter_type == expected["letter_type"] else "falsch"
    result["category"] = "ok" if got.category == expected["category"] else "falsch"
    return result


# ---------------------------------------------------------------------------
# Ablauf
# ---------------------------------------------------------------------------
def main() -> None:
    expected_path = TESTBRIEFE / "expected.json"
    letters = json.loads(expected_path.read_text(encoding="utf-8"))["letters"]

    missing = [l["file"] for l in letters if not (TESTBRIEFE / l["file"]).exists()]
    if missing:
        sys.exit(f"Bild nicht gefunden: {', '.join(missing)} (Dateiname in expected.json pruefen)")

    rows = []
    with httpx.Client(timeout=TIMEOUT_S) as client:
        try:
            print("Lade Modell ...")
            warm_up(client)
        except httpx.ConnectError:
            sys.exit("Ollama ist nicht erreichbar. Laeuft die Ollama-App?")

        for letter in letters:
            name = letter["file"]
            print(f"Lese {name} ...")
            image_b64 = prepare_image((TESTBRIEFE / name).read_bytes())

            start = time.perf_counter()
            raw, error, got = None, None, None
            try:
                raw = ask_model(client, image_b64)
                got = LetterExtraction.model_validate_json(raw)
            except httpx.TimeoutException:
                error = f"Zeitlimit ({TIMEOUT_S} s) ueberschritten"
            except ValidationError as exc:
                error = f"Antwort passt nicht zum Schema: {exc.error_count()} Fehler"
            seconds = time.perf_counter() - start

            checks = compare(letter, got) if got else {f: "falsch" for f in SCORED + ["letter_type", "category"]}
            rows.append({"letter": letter, "got": got, "raw": raw, "error": error,
                         "seconds": seconds, "checks": checks})

    print_report(rows)
    save_report(rows)


def print_report(rows: list[dict]) -> None:
    head = ["Brief", "Absender", "Datum", "Zeichen", "Betrag", "Frist", "Art", "Kateg.", "JSON", "Zeit"]
    keys = SCORED + ["letter_type", "category"]
    widths = [12, 9, 7, 8, 9, 9, 7, 7, 5, 7]

    def line(cells):
        return " | ".join(str(c).ljust(w) for c, w in zip(cells, widths))

    print()
    print(line(head))
    print("-" * (sum(widths) + 3 * (len(widths) - 1)))
    for r in rows:
        cells = [r["letter"]["file"]] + [r["checks"][k] for k in keys]
        cells += ["ja" if r["got"] else "NEIN", f"{r['seconds']:.1f} s"]
        print(line(cells))

    # Details zu allem, was nicht stimmt
    print("\nAbweichungen:")
    any_diff = False
    for r in rows:
        exp, got = r["letter"], r["got"]
        if r["error"]:
            print(f"  {exp['file']}: {r['error']}")
            any_diff = True
            continue
        for key in SCORED + ["letter_type", "category"]:
            if r["checks"][key] != "ok":
                want = exp["sender"] if key == "sender" else exp[key]
                have = getattr(got, key)
                have = iso(have) if isinstance(have, date) else have
                print(f"  {exp['file']} {key}: erwartet {want!r}, Modell {have!r}")
                any_diff = True
    if not any_diff:
        print("  keine")

    # Abnahmekriterien
    fields_ok = sum(r["checks"][k] == "ok" for r in rows for k in SCORED)
    types_ok = sum(r["checks"]["letter_type"] == "ok" for r in rows)
    cats_ok = sum(r["checks"]["category"] == "ok" for r in rows)
    json_ok = sum(r["got"] is not None for r in rows)
    bad_money_dates = sum(r["checks"][k] in ("ERFUNDEN", "FALSCH") for r in rows for k in ("amount", "deadline"))
    times = [r["seconds"] for r in rows if r["got"]]
    avg = sum(times) / len(times) if times else 0
    slowest = max(times) if times else 0
    n = len(rows)

    def verdict(ok: bool) -> str:
        return "BESTANDEN" if ok else "NICHT BESTANDEN"

    print("\nAbnahmekriterien:")
    print(f"  Felder richtig:               {fields_ok}/{5 * n}  (mind. {MIN_FIELDS})  {verdict(fields_ok >= MIN_FIELDS)}")
    print(f"  Erfundene/falsche Betraege+Fristen: {bad_money_dates}  (0 erlaubt)  {verdict(bad_money_dates == 0)}")
    print(f"  Briefart richtig:             {types_ok}/{n}  (mind. {MIN_TYPES})  {verdict(types_ok >= MIN_TYPES)}")
    print(f"  Gueltiges JSON:               {json_ok}/{n}  ({n} noetig)  {verdict(json_ok == n)}")
    print(f"  Zeit pro Brief:               Schnitt {avg:.1f} s, max {slowest:.1f} s  "
          f"(Ziel {TARGET_S} s, Grenze {LIMIT_S} s)  {verdict(slowest <= LIMIT_S)}")
    print(f"  (nur zur Info) Kategorie richtig: {cats_ok}/{n}")


def save_report(rows: list[dict]) -> None:
    """Rohantworten fuer den Arbeitsbericht speichern (bleibt ausserhalb von Git)."""
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M")
    out = TESTBRIEFE / f"ergebnis_{stamp}.json"
    data = [{
        "file": r["letter"]["file"],
        "seconds": round(r["seconds"], 1),
        "error": r["error"],
        "checks": r["checks"],
        "answer": r["got"].model_dump(mode="json") if r["got"] else r["raw"],
    } for r in rows]
    out.write_text(json.dumps({"model": MODEL, "max_side": MAX_SIDE, "results": data},
                              ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nGespeichert: {out}")


if __name__ == "__main__":
    main()