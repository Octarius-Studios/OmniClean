"""Ścieżki aplikacji — zasoby PyInstaller (_MEIPASS) i dane użytkownika (~/.steampurge)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

USER_DATA_DIRNAME = ".steampurge"


def is_frozen() -> bool:
    """True, gdy aplikacja działa jako skompilowany .exe (PyInstaller)."""
    return bool(getattr(sys, "frozen", False))


def bundle_dir() -> Path:
    """Katalog z rozpakowanymi zasobami (--onefile → sys._MEIPASS)."""
    if is_frozen():
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent


def user_data_dir() -> Path:
    """
    Bezwzględny katalog danych użytkownika (cache, logi).
    Zawsze poza folderem tymczasowym PyInstallera.
    """
    return Path(os.path.expanduser(f"~/{USER_DATA_DIRNAME}")).resolve()


def resource_path(*parts: str) -> Path:
    """Ścieżka do zasobu dołączonego do paczki (obrazy, motywy CustomTkinter itd.)."""
    return bundle_dir().joinpath(*parts)


def user_cache_file() -> Path:
    return user_data_dir() / "name_cache.json"


def user_logs_dir() -> Path:
    return user_data_dir() / "logs"


def ensure_user_data_dir() -> Path:
    """Tworzy ~/.steampurge/ jeśli nie istnieje."""
    path = user_data_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def configure_frozen_app() -> None:
    """Konfiguruje ścieżki zasobów po uruchomieniu z .exe."""
    ensure_user_data_dir()
    if not is_frozen():
        return

    ctk_bundle = resource_path("customtkinter")
    if ctk_bundle.is_dir():
        os.environ.setdefault("CUSTOMTKINTER_MAIN_PATH", str(ctk_bundle))
