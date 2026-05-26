"""Provider Steam — shader cache i Workshop."""

from __future__ import annotations

import re
from pathlib import Path

from omniclean.models import JunkEntry, JunkType, Launcher, ProviderScanResult
from omniclean.name_cache import NameCache
from omniclean.providers.base import BaseProvider
from omniclean.steam_path import discover_library_paths, find_steam_path
from omniclean.utils import folder_size, is_process_running
from omniclean.vdf import read_acf_fields


class SteamProvider(BaseProvider):
    def __init__(self, steam_path: Path | None = None) -> None:
        self._steam_path = steam_path or find_steam_path()

    @property
    def launcher(self) -> Launcher:
        return Launcher.STEAM

    def is_detected(self) -> bool:
        return self._steam_path is not None and self._steam_path.is_dir()

    def scan(self, name_cache: NameCache) -> ProviderScanResult:
        warnings: list[str] = []
        errors: list[str] = []
        entries: list[JunkEntry] = []

        if not self.is_detected():
            return ProviderScanResult(
                launcher=self.launcher,
                detected=False,
                entries=[],
                warnings=warnings,
                errors=errors,
            )

        assert self._steam_path is not None

        if is_process_running("steam.exe"):
            warnings.append(
                "Steam jest uruchomiony. Zalecamy zamknięcie klienta przed czyszczeniem."
            )

        library_paths, library_warnings = discover_library_paths(self._steam_path)
        warnings.extend(library_warnings)

        if not library_paths:
            errors.append("Nie znaleziono dostępnych bibliotek Steam.")
            return ProviderScanResult(
                launcher=self.launcher,
                detected=True,
                entries=[],
                warnings=warnings,
                errors=errors,
            )

        installed, read_errors = self._read_installed_games(library_paths, name_cache)
        errors.extend(read_errors)

        pending: list[tuple[str, JunkType, Path, int, Path]] = []
        for library in library_paths:
            pending.extend(self._scan_library(library, installed, errors))

        steam_appids = {appid for appid, *_ in pending}
        name_cache.resolve_missing(steam_appids)

        for appid, junk_type, folder_path, size, library in pending:
            entries.append(
                JunkEntry(
                    launcher=self.launcher,
                    entry_id=appid,
                    display_name=name_cache.display_name(appid),
                    junk_type=junk_type,
                    path=folder_path,
                    size_bytes=size,
                    source_root=library,
                )
            )

        entries.sort(
            key=lambda e: (
                e.source_root.drive.lower(),
                str(e.source_root).lower(),
                -e.size_bytes,
            )
        )

        return ProviderScanResult(
            launcher=self.launcher,
            detected=True,
            entries=entries,
            warnings=warnings,
            errors=errors,
            installed_count=len(installed),
        )

    def _read_installed_games(
        self,
        library_paths: list[Path],
        name_cache: NameCache,
    ) -> tuple[set[str], list[str]]:
        installed: set[str] = set()
        errors: list[str] = []

        for library in library_paths:
            steamapps = library / "steamapps"
            if not steamapps.is_dir():
                errors.append(f"[Steam] Brak folderu steamapps: {library}")
                continue
            for acf_file in steamapps.glob("appmanifest_*.acf"):
                try:
                    content = acf_file.read_text(encoding="utf-8", errors="ignore")
                    appid, name = read_acf_fields(content)
                    if not appid:
                        match = re.search(r"appmanifest_(\d+)\.acf", acf_file.name, re.I)
                        appid = match.group(1) if match else None
                    if appid:
                        installed.add(appid)
                        if name:
                            name_cache.remember(appid, name)
                except OSError as exc:
                    errors.append(f"[Steam] Nie można odczytać {acf_file.name}: {exc}")
        return installed, errors

    def _scan_library(
        self,
        library: Path,
        installed: set[str],
        errors: list[str],
    ) -> list[tuple[str, JunkType, Path, int, Path]]:
        pending: list[tuple[str, JunkType, Path, int, Path]] = []
        steamapps = library / "steamapps"
        targets = (
            (JunkType.SHADER_CACHE, steamapps / "shadercache"),
            (JunkType.WORKSHOP, steamapps / "workshop" / "content"),
        )
        for junk_type, folder in targets:
            if not folder.is_dir():
                continue
            for child in folder.iterdir():
                if child.is_dir() and child.name.isdigit() and child.name not in installed:
                    size, size_errors = folder_size(child)
                    for err in size_errors:
                        errors.append(f"[Steam] {err}")
                    pending.append((child.name, junk_type, child, size, library))
        return pending
