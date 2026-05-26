"""Narzędzia współdzielone przez providery."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def folder_size(path: Path) -> tuple[int, list[str]]:
    total = 0
    errors: list[str] = []
    if not path.exists():
        return 0, errors

    if path.is_file():
        try:
            return path.stat().st_size, errors
        except OSError as exc:
            return 0, [f"Brak dostępu: {path} ({exc})"]

    for root, _, files in os.walk(path, onerror=lambda e: errors.append(str(e))):
        for filename in files:
            file_path = Path(root) / filename
            try:
                total += file_path.stat().st_size
            except OSError as exc:
                errors.append(f"Brak dostępu: {file_path} ({exc})")
    return total, errors


def normalize_path(path: str | Path) -> str:
    return str(Path(str(path).replace("/", "\\"))).lower()


def is_process_running(process_name: str) -> bool:
    try:
        import psutil  # type: ignore[import-untyped]
    except ImportError:
        return _is_process_running_tasklist(process_name)

    target = process_name.lower()
    for proc in psutil.process_iter(["name"]):
        try:
            name = proc.info.get("name")
            if name and name.lower() == target:
                return True
        except Exception:  # noqa: BLE001
            continue
    return False


def _is_process_running_tasklist(process_name: str) -> bool:
    try:
        output = subprocess.check_output(
            ["tasklist", "/FI", f"IMAGENAME eq {process_name}", "/NH"],
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            text=True,
            errors="ignore",
        )
        return process_name.lower() in output.lower()
    except (OSError, subprocess.SubprocessError):
        return False


def local_appdata() -> Path:
    return Path(os.path.expandvars("%LOCALAPPDATA%"))


def program_data() -> Path:
    return Path(os.environ.get("ProgramData", r"C:\ProgramData"))
