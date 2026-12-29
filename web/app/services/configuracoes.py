"""Persistência segura das configurações locais do DIPJE Web (Windows DPAPI)."""
import base64
import configparser
import ctypes
import os
from pathlib import Path
from typing import Any

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
CONFIG_PATH = DATA_DIR / "config.ini"
HISTORY_LIMIT = 15


class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.c_ulong), ("pbData", ctypes.POINTER(ctypes.c_ubyte))]


def _blob(data: bytes):
    buffer = ctypes.create_string_buffer(data)
    return DATA_BLOB(len(data), ctypes.cast(buffer, ctypes.POINTER(ctypes.c_ubyte))), buffer


def encrypt(value: str) -> str:
    if not value:
        return ""
    if os.name != "nt":
        raise RuntimeError("A proteção de credenciais exige Windows (DPAPI).")
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    source, keepalive = _blob(value.encode("utf-8"))
    target = DATA_BLOB()
    crypt32.CryptProtectData.argtypes = [ctypes.POINTER(DATA_BLOB), ctypes.c_wchar_p,
        ctypes.POINTER(DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
        ctypes.POINTER(DATA_BLOB)]
    crypt32.CryptProtectData.restype = ctypes.c_bool
    if not crypt32.CryptProtectData(ctypes.byref(source), "DIPJE Web", None, None, None, 0, ctypes.byref(target)):
        raise ctypes.WinError()
    try:
        return "D:" + base64.b64encode(ctypes.string_at(target.pbData, target.cbData)).decode("ascii")
    finally:
        kernel32.LocalFree(target.pbData)


def decrypt(value: str) -> str:
    if not value:
        return ""
    if not value.startswith("D:") or os.name != "nt":
        return ""
    crypt32, kernel32 = ctypes.windll.crypt32, ctypes.windll.kernel32
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    source, keepalive = _blob(base64.b64decode(value[2:]))
    target = DATA_BLOB()
    description = ctypes.c_wchar_p()
    crypt32.CryptUnprotectData.argtypes = [ctypes.POINTER(DATA_BLOB), ctypes.POINTER(ctypes.c_wchar_p),
        ctypes.POINTER(DATA_BLOB), ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ulong,
        ctypes.POINTER(DATA_BLOB)]
    crypt32.CryptUnprotectData.restype = ctypes.c_bool
    if not crypt32.CryptUnprotectData(ctypes.byref(source), ctypes.byref(description), None, None, None, 0, ctypes.byref(target)):
        raise ctypes.WinError()
    try:
        return ctypes.string_at(target.pbData, target.cbData).decode("utf-8")
    finally:
        kernel32.LocalFree(target.pbData)


DEFAULTS = {
    "endpoint_prefix": "", "endpoint_suffix": "", "token": "", "login": "",
    "senha": "", "variaveis": "", "workers": "20", "rate": "0",
    "max_logs": "20", "teste_primeiro": False, "variaveis_historico": [],
}


def load_settings() -> dict[str, Any]:
    values = dict(DEFAULTS)
    if not CONFIG_PATH.exists():
        return values
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(CONFIG_PATH, encoding="utf-8")
    if "CONFIG" not in parser:
        return values
    section = parser["CONFIG"]
    for key in ("endpoint_prefix", "endpoint_suffix", "token", "login", "senha",
                "variaveis", "workers", "rate", "max_logs", "teste_primeiro",
                "variaveis_historico"):
        raw = section.get(key, "")
        try:
            decoded = decrypt(raw) if raw.startswith("D:") else raw
        except Exception:
            decoded = ""
        if key == "teste_primeiro":
            values[key] = decoded == "1"
        elif key == "variaveis_historico":
            values[key] = decoded.split("||")[:HISTORY_LIMIT] if decoded else []
        else:
            values[key] = decoded
    values["workers"] = values["workers"] or "20"
    values["rate"] = values["rate"] or "0"
    values["max_logs"] = values["max_logs"] or "20"
    return values


def save_settings(data: dict[str, Any]) -> dict[str, Any]:
    workers = int(data.get("workers", "20"))
    rate = float(data.get("rate", "0"))
    max_logs = int(data.get("max_logs", "20"))
    if not 1 <= workers <= 500:
        raise ValueError("Workers deve estar entre 1 e 500.")
    if rate < 0 or rate > 10000:
        raise ValueError("Rate limit deve estar entre 0 e 10000 requisições por segundo.")
    if not 10 <= max_logs <= 10000:
        raise ValueError("Máximo de logs deve estar entre 10 e 10000.")
    current = str(data.get("variaveis", "")).strip()
    history = list(data.get("variaveis_historico") or [])
    if current:
        history = [current] + [item for item in history if item != current]
    history = history[:HISTORY_LIMIT]

    raw = {
        "endpoint_prefix": str(data.get("endpoint_prefix", "")).strip(),
        "endpoint_suffix": str(data.get("endpoint_suffix", "")).strip(),
        "token": str(data.get("token", "")),
        "login": str(data.get("login", "")),
        "senha": str(data.get("senha", "")),
        "variaveis": current,
        "workers": str(workers),
        "rate": str(rate),
        "max_logs": str(max_logs),
        "teste_primeiro": "1" if data.get("teste_primeiro") else "0",
        "variaveis_historico": "||".join(history),
    }
    parser = configparser.ConfigParser(interpolation=None)
    parser["CONFIG"] = {key: encrypt(value) for key, value in raw.items()}
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    temporary = CONFIG_PATH.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        parser.write(stream)
    temporary.replace(CONFIG_PATH)
    return load_settings()
