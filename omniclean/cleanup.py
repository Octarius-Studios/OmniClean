"""Bezpieczne usuwanie folderów i plików z logiem."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from omniclean.models import JunkEntry
from omniclean.paths import user_logs_dir


@dataclass
class CleanupResult:
    deleted: list[JunkEntry]
    failed: list[tuple[JunkEntry, str]]
    log_file: Path


def _log_dir() -> Path:
    path = user_logs_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def _remove_path(path: Path) -> None:
    if path.is_file() or path.is_symlink():
        path.unlink(missing_ok=True)
    elif path.is_dir():
        shutil.rmtree(path)


def cleanup_entries(entries: list[JunkEntry]) -> CleanupResult:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = _log_dir() / f"cleanup_{timestamp}.log"

    deleted: list[JunkEntry] = []
    failed: list[tuple[JunkEntry, str]] = []
    lines: list[str] = [
        "OmniClean – log usuniętych plików (Octarius Studios)",
        f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]

    for entry in entries:
        try:
            if not entry.path.exists():
                failed.append((entry, "Ścieżka już nie istnieje."))
                lines.append(
                    f"BŁĄD | [{entry.launcher.value}] {entry.display_name} | "
                    f"{entry.junk_type.value} | {entry.path} | Brak pliku/folderu"
                )
                continue

            _remove_path(entry.path)
            deleted.append(entry)
            lines.append(
                f"USUNIĘTO | [{entry.launcher.value}] {entry.display_name} | "
                f"{entry.junk_type.value} | {entry.size_label} | {entry.path}"
            )
        except OSError as exc:
            failed.append((entry, str(exc)))
            lines.append(
                f"BŁĄD | [{entry.launcher.value}] {entry.display_name} | "
                f"{entry.junk_type.value} | {entry.path} | {exc}"
            )

    lines.extend(["", f"Usunięto pomyślnie: {len(deleted)}", f"Nieudane: {len(failed)}"])
    log_file.write_text("\n".join(lines), encoding="utf-8")

    return CleanupResult(deleted=deleted, failed=failed, log_file=log_file)
