# Postfach Pilot

Web-Anwendung, die internationalen Studierenden hilft, deutsche Behördenbriefe zu verstehen und Fristen im Blick zu behalten. Briefe werden hochgeladen, in Vorgängen gruppiert und – ab Meilenstein 2 – mit KI ausgelesen und in der eigenen Sprache erklärt.

Projekt im Modul **Angewandte LLMs** (BHT Berlin, WiSe 2026/27), Nour el Houda Tlili.

## Tech-Stack

| Schicht | Technologie |
|---|---|
| Frontend | React + TypeScript (Vite) |
| Backend | Python, FastAPI |
| Datenbank | PostgreSQL, SQLAlchemy, Alembic |
| Betrieb | Docker Compose |

## Projektstruktur

```
postfach-pilot/
├── backend/
│   ├── app/
│   │   ├── routers/      API-Endpunkte für Vorgänge, Briefe und Dashboard
│   │   ├── main.py       Einstiegspunkt der API
│   │   ├── database.py   Datenbankverbindung
│   │   ├── models.py     Datenbanktabellen
│   │   ├── schemas.py    Eingaben und Antworten der API
│   │   ├── services.py   Berechnete Werte wie Dringlichkeit und Sortierung
│   │   ├── seed.py       Demo-Daten anlegen (löscht vorhandene Daten)
│   │   └── storage.py    Hochgeladene Dateien prüfen und speichern
│   ├── migrations/       Alembic-Migrationen
│   └── tests/            Automatische Tests mit pytest
├── frontend/
│   └── src/
│       ├── api/          API-Aufrufe und TypeScript-Typen
│       ├── components/   Wiederverwendbare Bausteine wie Layout und Karten
│       ├── pages/        Dashboard, Vorgänge, Vorgang, Brief hinzufügen, Chat
│       ├── utils/        Fristen, Kategoriefarben und Formatierung
│       ├── App.tsx       Zuordnung der URLs zu den Seiten
│       └── index.css     Styles der Anwendung
├── compose.yml           Startet Frontend, Backend und Datenbank
└── .env.example          Vorlage für die Umgebungsvariablen
```

## Starten

Voraussetzung: Docker Desktop läuft.

```bash
cp .env.example .env
docker compose up -d --build
docker compose exec backend python -m app.seed
```

- `.env` enthält Zugangsdaten und liegt deshalb nicht im Repository. `.env.example` ist die Vorlage.
- Beim Start führt das Backend automatisch `alembic upgrade head` aus und legt so die Tabellen an.
- `app.seed` legt fünf Demo-Vorgänge an, deren Fristen sich nach dem heutigen Datum richten. **Achtung:** Der Befehl löscht vorher alle vorhandenen Vorgänge, Briefe und Dateien.

| Dienst | Adresse |
|---|---|
| Frontend | http://localhost:5173 |
| Backend | http://localhost:8000 |
| API-Dokumentation | http://localhost:8000/docs |
| Health-Check | http://localhost:8000/api/health |

Stoppen: `docker compose down` (die Daten bleiben erhalten). `docker compose down -v` löscht auch Datenbank und Uploads.

## Tests

```bash
docker compose exec backend pytest -v
docker compose exec frontend npm run lint
docker compose exec frontend npm run build
```

## Datenbank ändern

1. Modelle in `backend/app/models.py` anpassen
2. `docker compose exec backend alembic revision --autogenerate -m "Beschreibung"`
3. Erzeugte Datei in `backend/migrations/versions` prüfen
4. `docker compose exec backend alembic upgrade head`


## Hinweis

Postfach Pilot erklärt Briefe, ersetzt aber keine Rechtsberatung.