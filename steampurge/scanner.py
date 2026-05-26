"""Skanowanie biblioteki Steam i wykrywanie osieroconych folderów."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from steampurge.name_cache import NameCache
from steampurge.steam_path import discover_library_paths
from steampurge.vdf import read_acf_fields


class JunkType(str, Enum):
    SHADER_CACHE = "Shader Cache"
    WORKSHOP = "Workshop"


@dataclass
class OrphanedEntry:
    appid: str
    display_name: str
    junk_type: JunkType
    path: Path
    size_bytes: int
    library_root: Path

    @property
    def library_drive(self) -> str:
        drive = self.library_root.drive
        if drive:
            return drive
        return self.library_root.anchor or "?"

    @property
    def library_label(self) -> str:
        """Krótka etykieta biblioteki do wyświetlenia w UI (dysk + ścieżka)."""
        return f"{self.library_drive} — {self.library_root}"

    @property
    def size_label(self) -> str:
        size = self.size_bytes
        if size >= 1024 ** 3:
            return f"{size / (1024 ** 3):.2f} GB"
        if size >= 1024 ** 2:
            return f"{size / (1024 ** 2):.1f} MB"
        if size >= 1024:
            return f"{size / 1024:.1f} KB"
        return f"{size} B"

    @property
    def status(self) -> str:
        return "Odinstalowana – bezpieczne do usunięcia"


@dataclass
class ScanResult:
    steam_path: Path
    library_paths: list[Path]
    installed_appids: set[str]
    orphaned: list[OrphanedEntry]
    warnings: list[str]
    errors: list[str]

    @property
    def total_orphaned_bytes(self) -> int:
        return sum(entry.size_bytes for entry in self.orphaned)


def is_steam_running() -> bool:
    try:
        import psutil  # type: ignore[import-untyped]
    except ImportError:
        return _is_steam_running_tasklist()
    for proc in psutil.process_iter(["name"]):
        try:
            if proc.info["name"] and proc.info["name"].lower() == "steam.exe":
                return True
        except (psutil.Error, KeyError):
            continue
    return False


def _is_steam_running_tasklist() -> bool:
    import subprocess

    try:
        output = subprocess.check_output(
            ["tasklist", "/FI", "IMAGENAME eq steam.exe", "/NH"],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            text=True,
            errors="ignore",
        )
        return "steam.exe" in output.lower()
    except (OSError, subprocess.SubprocessError):
        return False


def read_installed_games(library_paths: list[Path], name_cache: NameCache) -> tuple[set[str], list[str]]:
    """Zbiera AppID zainstalowanych gier ze wszystkich bibliotek (pliki .acf)."""
    installed: set[str] = set()
    errors: list[str] = []

    for library in library_paths:
        steamapps = library / "steamapps"
        if not steamapps.is_dir():
            errors.append(f"Brak folderu steamapps w bibliotece: {library}")
            continue

        for acf_file in steamapps.glob("appmanifest_*.acf"):
            try:
                content = acf_file.read_text(encoding="utf-8", errors="ignore")
                appid, name = read_acf_fields(content)
                if not appid:
                    appid_match = re.search(r"appmanifest_(\d+)\.acf", acf_file.name, re.IGNORECASE)
                    appid = appid_match.group(1) if appid_match else None
                if appid:
                    installed.add(appid)
                    if name:
                        name_cache.remember(appid, name)
            except OSError as exc:
                errors.append(f"[{library}] Nie można odczytać {acf_file.name}: {exc}")

    return installed, errors


def folder_size(path: Path) -> tuple[int, list[str]]:
    total = 0
    errors: list[str] = []
    if not path.exists():
        return 0, errors

    for root, _, files in os.walk(path, onerror=lambda e: errors.append(str(e))):
        for filename in files:
            file_path = Path(root) / filename
            try:
                total += file_path.stat().st_size
            except OSError as exc:
                errors.append(f"Brak dostępu: {file_path} ({exc})")
    return total, errors


def _numeric_appid_dirs(base: Path) -> list[tuple[str, Path]]:
    if not base.is_dir():
        return []
    result: list[tuple[str, Path]] = []
    for child in base.iterdir():
        if child.is_dir() and child.name.isdigit():
            result.append((child.name, child))
    return result


def _scan_library_for_orphans(
    library: Path,
    installed: set[str],
    errors: list[str],
) -> list[tuple[str, JunkType, Path, int, Path]]:
    """Skanuje shadercache i workshop/content w jednej bibliotece."""
    pending: list[tuple[str, JunkType, Path, int, Path]] = []
    steamapps = library / "steamapps"

    targets = (
        (JunkType.SHADER_CACHE, steamapps / "shadercache"),
        (JunkType.WORKSHOP, steamapps / "workshop" / "content"),
    )

    for junk_type, folder in targets:
        for appid, folder_path in _numeric_appid_dirs(folder):
            if appid in installed:
                continue
            size, size_errors = folder_size(folder_path)
            for err in size_errors:
                errors.append(f"[{library}] {err}")
            pending.append((appid, junk_type, folder_path, size, library))

    return pending


def scan_orphaned(
    steam_path: Path,
    name_cache: NameCache,
) -> ScanResult:
    warnings: list[str] = []
    errors: list[str] = []

    if is_steam_running():
        warnings.append(
            "Steam jest uruchomiony. Zalecamy zamknięcie klienta przed czyszczeniem, "
            "aby uniknąć blokady plików."
        )

    library_paths, library_warnings = discover_library_paths(steam_path)
    warnings.extend(library_warnings)

    if not library_paths:
        errors.append("Nie znaleziono żadnej dostępnej biblioteki Steam do skanowania.")
        return ScanResult(
            steam_path=steam_path,
            library_paths=[],
            installed_appids=set(),
            orphaned=[],
            warnings=warnings,
            errors=errors,
        )

    installed, read_errors = read_installed_games(library_paths, name_cache)
    errors.extend(read_errors)

    pending: list[tuple[str, JunkType, Path, int, Path]] = []
    for library in library_paths:
        pending.extend(_scan_library_for_orphans(library, installed, errors))

    unique_orphan_appids = {appid for appid, *_ in pending}
    name_cache.resolve_missing(unique_orphan_appids)
    name_cache.save()

    orphaned: list[OrphanedEntry] = [
        OrphanedEntry(
            appid=appid,
            display_name=name_cache.display_name(appid),
            junk_type=junk_type,
            path=folder_path,
            size_bytes=size,
            library_root=library,
        )
        for appid, junk_type, folder_path, size, library in pending
    ]

    orphaned.sort(
        key=lambda e: (
            e.library_root.drive.lower(),
            str(e.library_root).lower(),
            -e.size_bytes,
            e.display_name.lower(),
        )
    )
    return ScanResult(
        steam_path=steam_path,
        library_paths=library_paths,
        installed_appids=installed,
        orphaned=orphaned,
        warnings=warnings,
        errors=errors,
    )
