"""Entry point of the Postfach Pilot backend."""

from fastapi import FastAPI

from app.routers import cases

app = FastAPI(title="Postfach Pilot API")
app.include_router(cases.router)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Report that the backend is running."""
    return {"status": "ok"}