"""Bezpieczne usuwanie folderów z logiem przywracania."""

from __future__ import annotations

import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from steampurge.paths import user_logs_dir
from steampurge.scanner import OrphanedEntry


@dataclass
class CleanupResult:
    deleted: list[OrphanedEntry]
    failed: list[tuple[OrphanedEntry, str]]
    log_file: Path


def _log_dir() -> Path:
    path = user_logs_dir()
    path.mkdir(parents=True, exist_ok=True)
    return path


def cleanup_entries(entries: list[OrphanedEntry]) -> CleanupResult:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = _log_dir() / f"cleanup_{timestamp}.log"

    deleted: list[OrphanedEntry] = []
    failed: list[tuple[OrphanedEntry, str]] = []
    lines: list[str] = [
        "SteamPurge – log usuniętych folderów",
        f"Data: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
        "",
    ]

    for entry in entries:
        try:
            if not entry.path.exists():
                failed.append((entry, "Folder już nie istnieje."))
                lines.append(
                    f"BŁĄD | {entry.display_name} (AppID {entry.appid}) | "
                    f"{entry.junk_type.value} | {entry.path} | Folder już nie istnieje."
                )
                continue

            shutil.rmtree(entry.path)
            deleted.append(entry)
            lines.append(
                f"USUNIĘTO | {entry.display_name} (AppID {entry.appid}) | "
                f"{entry.junk_type.value} | {entry.size_label} | {entry.path}"
            )
        except OSError as exc:
            failed.append((entry, str(exc)))
            lines.append(
                f"BŁĄD | {entry.display_name} (AppID {entry.appid}) | "
                f"{entry.junk_type.value} | {entry.path} | {exc}"
            )

    lines.extend(["", f"Usunięto pomyślnie: {len(deleted)}", f"Nieudane: {len(failed)}"])
    log_file.write_text("\n".join(lines), encoding="utf-8")

    return CleanupResult(deleted=deleted, failed=failed, log_file=log_file)
