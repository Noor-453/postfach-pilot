# Postfach Pilot

Web-Anwendung, die internationalen Studierenden hilft, deutsche Behördenbriefe zu verstehen und Fristen im Blick zu behalten. Ein Foto oder PDF eines Briefs wird von einem lokalen Sprachmodell ausgelesen. Die Anwendung schlägt dann den passenden Vorgang (Ordner) vor, warnt, wenn der Brief schon gespeichert ist, und beantwortet Fragen zu den eigenen Briefen im Chat.

Projekt im Modul **Angewandte LLMs** (BHT Berlin, WiSe 2026/27), Nour el Houda Tlili.

## Stand Meilenstein 2

| Bereich | Umgesetzt |
|---|---|
| Briefe lesen (F3–F5) | Foto (JPEG/PNG) oder PDF (bis 3 Seiten) hochladen → Modell liest Absender, Datum, Aktenzeichen, Betrag, Frist, Briefart und Kategorie → Formular wird vorausgefüllt, die Nutzerin prüft und speichert |
| Sortieren (F7) | Gleiche Nummer → derselbe Vorgang; sonst wählt das Modell unter den eigenen Vorgängen (oder schlägt keinen vor) |
| Dubletten | Warnung, wenn ein fast gleicher Brief schon gespeichert ist (Nummer ≥ 85 % ähnlich + Datum, Briefart, Betrag, Frist) |
| Status pro Brief | offen / wartet / erledigt; Status und Frist des Vorgangs ergeben sich aus seinen Briefen |
| Login (F1, NF1, NF3) | Registrieren und Anmelden; Passwörter nur als Argon2-Hash; JWT-Token; jede Nutzerin sieht nur ihre eigenen Vorgänge und Briefe |
| Profil | Name ändern, Passwort ändern, Konto löschen (löscht alle Vorgänge, Briefe und Dateien) |
| Chat (F9, einfache Version) | Freie Fragen zu den eigenen Briefen (z. B. „Was muss ich diese Woche bezahlen?“); das Modell bekommt die eigenen Vorgänge als Daten, antwortet in der Sprache der Frage, erfindet keine Daten (z. B. keine Kontonummern) und gibt keine Rechtsberatung. RAG mit Embeddings ist für Meilenstein 3 geplant |
| Brief erklären (F6) | Knopf „Erklären“ an jedem Brief mit Datei: der Chat liest die gespeicherte Datei (Bild und genauer PDF-Text) und erklärt den Brief in der Sprache der Frage, mit Rückfragen (z. B. „Was ist die IBAN?“). Es wird nichts zusätzlich gespeichert |
| Startseite | Countdown-Ring bis zur nächsten Frist, Status-Kacheln, Kartenstapel „Jetzt dran“ zum Wischen (überfällige Vorgänge zuerst, mit dem Betrag des neuesten offenen Briefs) |
| Oberfläche | Mobile first mit Leiste unten; auf dem Computer (ab 900 px) Seitenleiste und zweispaltiges Layout |
| Datenschutz (NF2, NF4) | Modell läuft lokal (Ollama), Briefe verlassen das Gerät nicht; Analyse speichert nichts; Brieftext wird dem Modell als Daten markiert, Anweisungen im Brief werden nicht befolgt |
| Fehlerbehandlung | Modell nicht erreichbar → 503, zu langsam → 504, ungültige Antwort → 502; jede Antwort wird gegen ein Schema geprüft |

## Tech-Stack

| Schicht | Technologie |
|---|---|
| Frontend | React + TypeScript (Vite) |
| Backend | Python, FastAPI |
| Datenbank | PostgreSQL, SQLAlchemy, Alembic |
| Sprachmodell | Ollama mit `qwen3-vl:8b-instruct` (lokal, Vision-Modell) |
| Login | Argon2 (pwdlib), JWT (PyJWT) |
| Betrieb | Docker Compose |

## Projektstruktur

```
postfach-pilot/
├── backend/
│   ├── app/
│   │   ├── routers/          API-Endpunkte für Vorgänge, Briefe, Dashboard und Chat
│   │   ├── main.py           Einstiegspunkt der API
│   │   ├── auth.py           Registrieren, Anmelden, Token prüfen, Profil
│   │   ├── database.py       Datenbankverbindung
│   │   ├── models.py         Datenbanktabellen (users, cases, letters)
│   │   ├── schemas.py        Eingaben und Antworten der API
│   │   ├── llm.py            Verbindung zum Sprachmodell (aus .env austauschbar)
│   │   ├── letter_analysis.py  Prompt, Bild/PDF vorbereiten, Antwort prüfen
│   │   ├── case_matching.py  Vorgang vorschlagen, Dubletten finden
│   │   ├── services.py       Status, Fristen, Dringlichkeit, Sortierung
│   │   ├── seed.py           Demo-Daten anlegen (löscht vorhandene Daten)
│   │   └── storage.py        Hochgeladene Dateien prüfen und speichern
│   ├── migrations/           Alembic-Migrationen
│   ├── scripts/
│   │   └── acceptance_test.py  Abnahmetest des Modells mit echten Briefen
│   └── tests/                Automatische Tests mit pytest
├── frontend/
│   └── src/
│       ├── api/              API-Aufrufe (mit Token) und TypeScript-Typen
│       ├── auth/             Anmeldezustand (React Context)
│       ├── components/       Layout, Karten (Brief mit „Erklären“), Countdown-Ring, Kartenstapel, Schutz der Seiten (RequireAuth)
│       ├── pages/            Login, Dashboard, Vorgänge, Vorgang, Brief hinzufügen, Chat, Profil
│       ├── utils/            Fristen, Kategoriefarben und Formatierung
│       ├── App.tsx           Zuordnung der URLs zu den Seiten
│       └── index.css         Styles der Anwendung
├── compose.yml               Startet Frontend, Backend und Datenbank
└── .env.example              Vorlage für die Umgebungsvariablen
```

## Voraussetzungen

1. **Docker Desktop** läuft.
2. **Ollama** ist installiert (https://ollama.com) und läuft direkt auf dem Rechner (nicht in Docker, damit es die GPU des Macs nutzt).
3. Das Modell ist geladen (einmalig, ca. 6 GB):
   ```bash
   ollama pull qwen3-vl:8b-instruct
   ```

Getestet auf einem MacBook Air (Apple M5, 24 GB RAM). Andere große Programme (z. B. Unity) sollten während der Analyse geschlossen sein.

## Starten

```bash
cp .env.example .env
```

In `.env` einen eigenen geheimen Schlüssel für die Login-Token eintragen (mindestens 32 Zeichen):

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
# Ausgabe in .env bei JWT_SECRET= einsetzen
```

Dann:

```bash
docker compose up -d --build
docker compose exec backend python -m app.seed
```

- `.env` enthält Zugangsdaten und liegt deshalb nicht im Repository. `.env.example` ist die Vorlage.
- Beim Start führt das Backend automatisch `alembic upgrade head` aus und legt so die Tabellen an.
- `app.seed` legt eine Demo-Nutzerin mit fünf Vorgängen an, deren Fristen sich nach dem heutigen Datum richten. **Achtung:** Der Befehl löscht vorher alle vorhandenen Nutzerinnen, Vorgänge, Briefe und Dateien.

**Demo-Zugang:** `demo@postfach-pilot.de` / `pilot2026`. Eigene Konten lassen sich auf der Login-Seite unter „Registrieren“ anlegen.

| Dienst | Adresse |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| API-Dokumentation | http://localhost:8000/docs (oben rechts „Authorize“ zum Anmelden) |
| Health-Check | http://localhost:8000/api/health |

Stoppen: `docker compose down` (die Daten bleiben erhalten). `docker compose down -v` löscht auch Datenbank und Uploads.

## Umgebungsvariablen (`.env`)

| Variable | Bedeutung |
|---|---|
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Zugang zur Datenbank |
| `LLM_PROVIDER` | Anbieter des Sprachmodells (zurzeit `ollama`) |
| `LLM_MODEL` | Modellname, z. B. `qwen3-vl:8b-instruct`; ein anderes Modell braucht keine Codeänderung (NF9) |
| `OLLAMA_URL` | Adresse von Ollama aus Sicht des Containers, z. B. `http://host.docker.internal:11434` |
| `LLM_TIMEOUT` | Sekunden, nach denen ein Modellaufruf abbricht (dann 504) |
| `JWT_SECRET` | Geheimer Schlüssel für die Login-Token (mindestens 32 Zeichen, nie committen) |
| `JWT_EXPIRE_HOURS` | Gültigkeit eines Login-Tokens in Stunden |

Hinweis: Die erste Analyse nach dem Start dauert länger (30–60 s), weil Ollama das Modell erst in den Speicher lädt. Danach braucht ein Brief etwa 11 s.

## Tests

### Automatische Tests

```bash
docker compose exec backend pytest -q
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
```

Die 145 pytest-Tests laufen gegen eine eigene Testdatenbank. Das Sprachmodell wird dabei durch ein Ersatz-Modell (`FakeLLM`) ersetzt. So prüfen die Tests ohne Ollama die Fehlerbehandlung (502/503/504), die Prüfung der Modellantworten, das Sortieren, die Dublettenwarnung, den Chat und das Erklären von Briefen, das Profil und den Login (u. a. dass eine Nutzerin die Daten einer anderen nie sieht, auch nicht im Chat).

### Abnahmetest des Modells

Prüft, wie gut das echte Modell fünf echte Briefe liest. Die Briefe und Sollwerte (`expected.json`) liegen wegen persönlicher Daten nicht im Repository, sondern in `~/Documents/testbriefe`.

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate   # einmalig
pip install -r requirements.txt                       # einmalig
python -m scripts.acceptance_test
```

Abnahmekriterien: mindestens 22 von 25 Feldern richtig, keine erfundenen oder falschen Beträge und Fristen, Briefart bei mindestens 4 von 5 Briefen richtig, 5 von 5 gültige JSON-Antworten, Ziel 10 s pro Brief (Grenze 20 s). Letztes Ergebnis (Prompt v5): 25/25 Felder, 5/5 Briefarten, 0 falsche Beträge oder Fristen.

## Datenbank ändern

1. Modelle in `backend/app/models.py` anpassen
2. `docker compose exec backend alembic revision --autogenerate -m "Beschreibung"`
3. Erzeugte Datei in `backend/migrations/versions` prüfen
4. `docker compose exec backend alembic upgrade head`

## Bekannte Grenzen

- Das Login-Token liegt im `localStorage` des Browsers. Für einen echten Betrieb wären ein httpOnly-Cookie und HTTPS sicherer.
- Von PDFs werden die ersten 3 Seiten gelesen. Bei PDFs mit Textebene bekommt das Modell den Text aller 3 Seiten, aber nur Seite 1 als Bild; gescannte PDFs ohne Text schickt die App Seite für Seite als Bild (dauert länger).
- Bei unscharfen Fotos kann das Modell Ziffern falsch lesen (z. B. Jahreszahl). Deshalb prüft die Nutzerin jedes Ergebnis vor dem Speichern.
- Der allgemeine Chat kennt nur die gespeicherten Felder (Absender, Datum, Zeichen, Betrag, Frist, Status). Den vollständigen Brief liest er nur über „Erklären“, und nur bei Briefen mit gespeicherter Datei.
- „Erklären“ dauert länger als eine normale Antwort (bis etwa eine Minute), weil das Modell das Bild jedes Mal neu liest. Die erste Anfrage nach dem Start ist am langsamsten, weil Ollama das Modell erst lädt.
- Das Modell kann Angaben im Brief falsch deuten (z. B. ein Minuszeichen im Kontostand als zweiten Betrag). Wichtige Angaben wie IBAN und Betrag sollten im Brief geprüft werden.
- Die Oberfläche ist Deutsch; der Assistent antwortet in der Sprache der Frage.

## Hinweis

Postfach Pilot erklärt Briefe, ersetzt aber keine Rechtsberatung.