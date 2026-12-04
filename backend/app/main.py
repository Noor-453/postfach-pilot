"""Entry point of the Postfach Pilot backend."""

from fastapi import FastAPI

from app import auth
from app.routers import cases, chat, dashboard, letters

app = FastAPI(title="Postfach Pilot API")
app.include_router(auth.router)
app.include_router(cases.router)
app.include_router(letters.router)
app.include_router(dashboard.router)
app.include_router(chat.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Report that the backend is running."""
    return {"status": "ok"}