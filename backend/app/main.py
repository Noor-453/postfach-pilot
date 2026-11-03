"""Entry point of the Postfach Pilot backend."""

from fastapi import FastAPI

app = FastAPI(title="Postfach Pilot API")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Report that the backend is running."""
    return {"status": "ok"}
