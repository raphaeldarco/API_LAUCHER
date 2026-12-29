"""Inicializador do DIPJE Web local."""

from __future__ import annotations

import threading
import time
import webbrowser
from pathlib import Path
import sys

import uvicorn


BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from app.main import app  # noqa: E402


def abrir_navegador() -> None:
    time.sleep(1.2)
    webbrowser.open("http://127.0.0.1:8000")


if __name__ == "__main__":
    threading.Thread(target=abrir_navegador, daemon=True).start()
    uvicorn.run(
        app,
        host="127.0.0.1",
        port=8000,
        log_level="info",
        access_log=False,
    )
