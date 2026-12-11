"""Inicializador DIPJE: instala e inicia o pacote da última GitHub Release."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from pathlib import Path
import tkinter as tk
from tkinter import messagebox


OWNER = "raphaeldarco"
REPOSITORY = "API_LAUCHER"
ASSET_NAME = "DIPJE-Windows.zip"
APP_EXE = "API_Dipje.exe"
APP_NAME = "DIPJE"
MAX_PACKAGE_SIZE = 500 * 1024 * 1024


def install_dir() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent


def github_request(url: str) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
            "User-Agent": "DIPJE-Updater",
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read(MAX_PACKAGE_SIZE + 1)


def get_release() -> dict:
    url = f"https://api.github.com/repos/{OWNER}/{REPOSITORY}/releases/latest"
    release = json.loads(github_request(url).decode("utf-8"))
    if release.get("draft") or release.get("prerelease"):
        raise RuntimeError("A última versão encontrada não é uma versão estável publicada.")
    asset = next(
        (item for item in release.get("assets", []) if item.get("name") == ASSET_NAME),
        None,
    )
    if not asset or not asset.get("browser_download_url"):
        raise RuntimeError(f"A Release não contém o arquivo obrigatório {ASSET_NAME}.")
    if not asset["browser_download_url"].startswith("https://github.com/"):
        raise RuntimeError("O endereço do pacote não é confiável.")
    return {"tag": release["tag_name"], "asset": asset}


def download_package(asset: dict, destination: Path) -> None:
    data = github_request(asset["browser_download_url"])
    if len(data) > MAX_PACKAGE_SIZE:
        raise RuntimeError("O pacote excede o tamanho máximo permitido.")
    expected_digest = asset.get("digest", "")
    if expected_digest.startswith("sha256:"):
        actual_digest = hashlib.sha256(data).hexdigest()
        if actual_digest.lower() != expected_digest.split(":", 1)[1].lower():
            raise RuntimeError("A verificação de integridade do pacote falhou.")
    destination.write_bytes(data)


def extract_package(package: Path, destination: Path, version: str) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(package) as archive:
        files = [entry for entry in archive.infolist() if not entry.is_dir()]
        exe_entries = [entry for entry in files if Path(entry.filename).name == APP_EXE]
        if len(exe_entries) != 1:
            raise RuntimeError(f"O pacote deve conter exatamente um {APP_EXE}.")
        entry = exe_entries[0]
        if Path(entry.filename).is_absolute() or ".." in Path(entry.filename).parts:
            raise RuntimeError("O pacote contém um caminho inválido.")
        if entry.file_size > MAX_PACKAGE_SIZE:
            raise RuntimeError("O executável no pacote excede o tamanho máximo permitido.")
        with archive.open(entry) as source, (destination / APP_EXE).open("wb") as target:
            shutil.copyfileobj(source, target)
    (destination / "version.txt").write_text(version, encoding="utf-8")


def current_version(app_dir: Path) -> str:
    try:
        return (app_dir / "version.txt").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def apply_update(release: dict, root: Path) -> Path:
    app_dir = root / "app"
    if current_version(app_dir) == release["tag"] and (app_dir / APP_EXE).is_file():
        return app_dir / APP_EXE

    root.mkdir(parents=True, exist_ok=True)
    temp = Path(tempfile.mkdtemp(prefix=".dipje-update-", dir=root))
    try:
        package = temp / ASSET_NAME
        stage = temp / "app-new"
        download_package(release["asset"], package)
        extract_package(package, stage, release["tag"])

        backup = root / "app-old"
        if backup.exists():
            shutil.rmtree(backup)
        if app_dir.exists():
            app_dir.rename(backup)
        try:
            stage.rename(app_dir)
        except Exception:
            if backup.exists() and not app_dir.exists():
                backup.rename(app_dir)
            raise
        if backup.exists():
            shutil.rmtree(backup)
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    return app_dir / APP_EXE


def main() -> int:
    root = install_dir()
    try:
        release = get_release()
        executable = apply_update(release, root)
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, zipfile.BadZipFile, OSError, RuntimeError) as error:
        existing = root / "app" / APP_EXE
        if existing.is_file():
            messagebox.showwarning(
                APP_NAME,
                f"Não foi possível verificar/instalar atualizações.\n{error}\n\n"
                "O DIPJE será iniciado com a versão já instalada.",
            )
            executable = existing
        else:
            messagebox.showerror(
                APP_NAME,
                f"Não foi possível baixar o DIPJE.\n{error}\n\n"
                "Verifique a conexão e se existe uma Release publicada no GitHub.",
            )
            return 1

    environment = os.environ.copy()
    environment["DIPJE_DATA_DIR"] = str(root)
    environment["DIPJE_VERSION"] = current_version(executable.parent).removeprefix("v")
    try:
        subprocess.Popen([str(executable)], cwd=str(root), env=environment)
    except OSError as error:
        messagebox.showerror(APP_NAME, f"Não foi possível iniciar o DIPJE.\n{error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
