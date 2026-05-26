"""Prosty parser plików VDF/ACF używanych przez Steam."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any


def parse_vdf(text: str) -> dict[str, Any]:
    """Parsuje tekst VDF do zagnieżdżonego słownika."""
    tokens = _tokenize(text)
    result, _ = _parse_block(tokens, 0)
    return result


def _tokenize(text: str) -> list[str]:
    pattern = re.compile(r'"([^"\\]*(?:\\.[^"\\]*)*)"|(\{|\})')
    return [m.group(1) if m.group(1) is not None else m.group(2) for m in pattern.finditer(text)]


def _parse_block(tokens: list[str], index: int) -> tuple[dict[str, Any], int]:
    data: dict[str, Any] = {}
    while index < len(tokens):
        token = tokens[index]
        if token == "}":
            return data, index + 1
        if index + 1 >= len(tokens):
            break
        key = token
        value_token = tokens[index + 1]
        if value_token == "{":
            nested, index = _parse_block(tokens, index + 2)
            data[key] = nested
        else:
            data[key] = value_token
            index += 2
            continue
    return data, index


def read_acf_fields(content: str) -> tuple[str | None, str | None]:
    """Wyciąga appid i name z pliku manifestu ACF."""
    appid_match = re.search(r'"appid"\s+"(\d+)"', content, re.IGNORECASE)
    name_match = re.search(r'"name"\s+"(.+)"', content, re.IGNORECASE)
    appid = appid_match.group(1) if appid_match else None
    name = name_match.group(1) if name_match else None
    return appid, name


def _normalize_library_path(raw_path: str) -> str:
    """Normalizuje ścieżkę biblioteki z pliku VDF (np. C:\\\\Gry -> C:\\Gry)."""
    return raw_path.replace("\\\\", "\\").replace("/", "\\").strip()


def _looks_like_windows_path(value: str) -> bool:
    value = value.strip()
    if len(value) < 3:
        return False
    if value[1:3] == ":\\":
        return True
    if value.startswith("\\\\"):
        return True
    return False


def extract_library_paths_from_vdf(data: dict[str, Any]) -> list[str]:
    """
    Wyciąga ścieżki bibliotek z sparsowanego libraryfolders.vdf.

    Obsługuje format nowoczesny (pole "path" w bloku biblioteki)
    oraz starszy (numeryczny klucz -> ścieżka jako wartość tekstowa).
    """
    paths: list[str] = []
    seen: set[str] = set()

    def add_path(raw: str) -> None:
        normalized = _normalize_library_path(raw)
        key = normalized.lower()
        if key and key not in seen and _looks_like_windows_path(normalized):
            seen.add(key)
            paths.append(normalized)

    def walk(node: object) -> None:
        if not isinstance(node, dict):
            return

        path_value = node.get("path")
        if isinstance(path_value, str):
            add_path(path_value)

        for key, value in node.items():
            if key.lower() == "path":
                continue
            if isinstance(value, str) and key.isdigit() and _looks_like_windows_path(value):
                add_path(value)
            elif isinstance(value, dict):
                walk(value)

    walk(data)
    return paths


def parse_library_folders_file(vdf_path: Path) -> list[str]:
    """Parsuje pojedynczy plik libraryfolders.vdf i zwraca listę ścieżek."""
    if not vdf_path.is_file():
        return []
    try:
        content = vdf_path.read_text(encoding="utf-8", errors="ignore")
        data = parse_vdf(content)
    except OSError:
        return []
    return extract_library_paths_from_vdf(data)


def parse_library_folders(steam_path: Path) -> list[str]:
    """
    Odczytuje wszystkie znane lokalizacje pliku libraryfolders.vdf
    w obrębie instalacji Steam i zwraca unikalne ścieżki bibliotek.
    """
    candidates = (
        steam_path / "steamapps" / "libraryfolders.vdf",
        steam_path / "config" / "libraryfolders.vdf",
        steam_path / "steamapps" / "libraryfolder.vdf",
    )

    paths: list[str] = []
    seen: set[str] = set()

    for vdf_file in candidates:
        for raw_path in parse_library_folders_file(vdf_file):
            key = raw_path.lower()
            if key not in seen:
                seen.add(key)
                paths.append(raw_path)

    return paths
