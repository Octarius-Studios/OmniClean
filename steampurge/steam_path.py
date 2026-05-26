"""Wykrywanie ścieżki instalacji Steam i bibliotek na wielu dyskach."""

from __future__ import annotations

import os
import winreg
from pathlib import Path

from steampurge.vdf import parse_library_folders


DEFAULT_STEAM_PATHS = (
    Path(r"C:\Program Files (x86)\Steam"),
    Path(r"C:\Program Files\Steam"),
    Path(os.path.expandvars(r"%ProgramFiles(x86)%\Steam")),
    Path(os.path.expandvars(r"%ProgramFiles%\Steam")),
)


def _read_registry_steam_path() -> Path | None:
    keys = (
        (winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Valve\Steam"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Valve\Steam"),
    )
    for hive, subkey in keys:
        try:
            with winreg.OpenKey(hive, subkey) as key:
                value, _ = winreg.QueryValueEx(key, "SteamPath")
                if value:
                    path = Path(value.replace("/", "\\"))
                    if path.is_dir():
                        return path
        except OSError:
            continue
    return None


def find_steam_path() -> Path | None:
    """Zwraca ścieżkę folderu Steam lub None, jeśli nie znaleziono."""
    registry_path = _read_registry_steam_path()
    if registry_path is not None:
        return registry_path

    for candidate in DEFAULT_STEAM_PATHS:
        if candidate.is_dir() and (candidate / "steam.exe").is_file():
            return candidate

    return None


def discover_library_paths(steam_path: Path) -> tuple[list[Path], list[str]]:
    """
    Zwraca wszystkie biblioteki Steam (główna + dodatkowe dyski z libraryfolders.vdf).

    Tuple: (lista istniejących folderów bibliotek, ostrzeżenia o niedostępnych ścieżkach)
    """
    libraries: list[Path] = []
    warnings: list[str] = []
    seen: set[str] = set()

    def register(path: Path, *, required: bool = False) -> None:
        try:
            resolved = path.resolve()
        except OSError:
            resolved = path

        key = str(resolved).lower()
        if key in seen:
            return
        seen.add(key)

        if resolved.is_dir():
            libraries.append(resolved)
        elif required:
            warnings.append(f"Główna biblioteka Steam jest niedostępna: {resolved}")
        else:
            warnings.append(f"Pominięto niedostępną bibliotekę z libraryfolders.vdf: {resolved}")

    register(steam_path, required=True)

    for raw_path in parse_library_folders(steam_path):
        register(Path(raw_path))

    return libraries, warnings
