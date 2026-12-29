"""Aplicação web local do DIPJE."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles


APP_DIR = Path(__file__).resolve().parent
STATIC_DIR = APP_DIR / "static"

app = FastAPI(
    title="DIPJE Web",
    version="0.1.0-dev",
    docs_url=None,
    redoc_url=None,
)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def pagina_inicial() -> FileResponse:
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/api/health")
def health() -> dict[str, str]:
    """Confirma que o backend local está respondendo."""
    return {
        "status": "online",
        "application": "DIPJE Web",
        "version": app.version,
        "mode": "local",
    }
