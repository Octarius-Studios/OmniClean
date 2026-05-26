"""Wspólne modele danych dla wszystkich providerów."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Launcher(str, Enum):
    STEAM = "Steam"
    EPIC = "Epic"
    GOG = "GOG"


class JunkType(str, Enum):
    SHADER_CACHE = "Shader Cache"
    WORKSHOP = "Workshop"
    CRASH_LOG = "Logi crashów"
    LAUNCHER_CACHE = "Cache launchera"
    UNREAL_CACHE = "Unreal Cache"
    REDIST_LOG = "Logi redist"


@dataclass
class JunkEntry:
    launcher: Launcher
    entry_id: str
    display_name: str
    junk_type: JunkType
    path: Path
    size_bytes: int
    source_root: Path

    @property
    def listing_title(self) -> str:
        return f"[{self.launcher.value}] {self.display_name}"

    @property
    def source_drive(self) -> str:
        drive = self.source_root.drive
        if drive:
            return drive
        return self.source_root.anchor or "?"

    @property
    def source_label(self) -> str:
        return f"{self.source_drive} — {self.source_root}"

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
        return "Bezpieczne do usunięcia"


@dataclass
class ProviderScanResult:
    launcher: Launcher
    detected: bool
    entries: list[JunkEntry] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    errors: list[str] = field(default_factory=list)
    installed_count: int = 0


@dataclass
class ScanResult:
    entries: list[JunkEntry]
    detected_platforms: list[str]
    warnings: list[str]
    errors: list[str]
    installed_games_total: int
    provider_results: list[ProviderScanResult]

    @property
    def total_bytes(self) -> int:
        return sum(entry.size_bytes for entry in self.entries)
