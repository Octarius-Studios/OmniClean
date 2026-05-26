"""Provider Epic Games Store — manifesty, logi crashów, cache Unreal."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from omniclean.models import JunkEntry, JunkType, Launcher, ProviderScanResult
from omniclean.name_cache import NameCache
from omniclean.providers.base import BaseProvider
from omniclean.utils import folder_size, local_appdata, normalize_path, program_data


@dataclass
class EpicGameInfo:
    display_name: str
    install_location: Path
    catalog_id: str
    is_installed: bool


class EpicProvider(BaseProvider):
    MANIFESTS_DIR = program_data() / "Epic" / "EpicGamesLauncher" / "Data" / "Manifests"
    CRASHES_DIR = local_appdata() / "EpicGamesLauncher" / "Saved" / "Crashes"
    UNREAL_DIR = local_appdata() / "UnrealEngine"

    @property
    def launcher(self) -> Launcher:
        return Launcher.EPIC

    def is_detected(self) -> bool:
        return (
            self.MANIFESTS_DIR.is_dir()
            or self.CRASHES_DIR.is_dir()
            or self.UNREAL_DIR.is_dir()
        )

    def scan(self, name_cache: NameCache) -> ProviderScanResult:
        del name_cache  # Epic używa DisplayName z manifestów
        warnings: list[str] = []
        errors: list[str] = []
        entries: list[JunkEntry] = []

        if not self.is_detected():
            return ProviderScanResult(
                launcher=self.launcher,
                detected=False,
            )

        games, manifest_errors = self._read_manifests()
        errors.extend(manifest_errors)
        installed = [g for g in games if g.is_installed]
        uninstalled = [g for g in games if not g.is_installed]

        entries.extend(self._scan_crash_logs(errors))
        entries.extend(self._scan_unreal_cache(uninstalled, errors))

        return ProviderScanResult(
            launcher=self.launcher,
            detected=True,
            entries=entries,
            warnings=warnings,
            errors=errors,
            installed_count=len(installed),
        )

    def _read_manifests(self) -> tuple[list[EpicGameInfo], list[str]]:
        games: list[EpicGameInfo] = []
        errors: list[str] = []

        if not self.MANIFESTS_DIR.is_dir():
            return games, errors

        for item_file in self.MANIFESTS_DIR.glob("*.item"):
            try:
                data = self._parse_item_file(item_file)
                if not data:
                    continue
                display_name = str(data.get("DisplayName", "")).strip()
                install_raw = str(data.get("InstallLocation", "")).strip()
                catalog_id = str(data.get("CatalogItemId", item_file.stem))
                if not display_name:
                    display_name = f"Epic {catalog_id}"
                install_path = Path(install_raw) if install_raw else Path()
                is_installed = bool(install_raw) and install_path.is_dir()
                games.append(
                    EpicGameInfo(
                        display_name=display_name,
                        install_location=install_path,
                        catalog_id=catalog_id,
                        is_installed=is_installed,
                    )
                )
            except OSError as exc:
                errors.append(f"[Epic] Nie można odczytać {item_file.name}: {exc}")

        return games, errors

    @staticmethod
    def _parse_item_file(path: Path) -> dict | None:
        raw = path.read_bytes()
        text = raw.decode("utf-8", errors="ignore")
        start = text.find("{")
        if start < 0:
            return None
        try:
            payload = json.loads(text[start:])
        except json.JSONDecodeError:
            return None
        return payload if isinstance(payload, dict) else None

    def _scan_crash_logs(self, errors: list[str]) -> list[JunkEntry]:
        entries: list[JunkEntry] = []
        if not self.CRASHES_DIR.is_dir():
            return entries

        for child in self.CRASHES_DIR.iterdir():
            size, size_errors = folder_size(child)
            for err in size_errors:
                errors.append(f"[Epic] {err}")
            if size == 0 and child.is_dir() and not any(child.iterdir()):
                continue
            entries.append(
                JunkEntry(
                    launcher=self.launcher,
                    entry_id=f"crash-{child.name}",
                    display_name=f"Log crashów Epic ({child.name})",
                    junk_type=JunkType.CRASH_LOG,
                    path=child,
                    size_bytes=size,
                    source_root=self.CRASHES_DIR,
                )
            )
        return entries

    def _scan_unreal_cache(
        self,
        uninstalled: list[EpicGameInfo],
        errors: list[str],
    ) -> list[JunkEntry]:
        entries: list[JunkEntry] = []
        if not self.UNREAL_DIR.is_dir():
            return entries

        uninstalled_folder_names = {
            game.install_location.name.lower()
            for game in uninstalled
            if game.install_location.name
        }

        derived = self.UNREAL_DIR / "Common" / "DerivedDataCache"
        if derived.is_dir():
            size, size_errors = folder_size(derived)
            for err in size_errors:
                errors.append(f"[Epic] {err}")
            if size > 0:
                entries.append(
                    JunkEntry(
                        launcher=self.launcher,
                        entry_id="unreal-derived-data",
                        display_name="Unreal Cache (DerivedDataCache)",
                        junk_type=JunkType.UNREAL_CACHE,
                        path=derived,
                        size_bytes=size,
                        source_root=self.UNREAL_DIR,
                    )
                )

        for child in self.UNREAL_DIR.iterdir():
            if not child.is_dir() or child.name.lower() == "common":
                continue
            child_key = child.name.lower()
            matched_game = next(
                (g.display_name for g in uninstalled if normalize_path(g.install_location.name) == child_key),
                None,
            )
            if child_key in uninstalled_folder_names or matched_game:
                size, size_errors = folder_size(child)
                for err in size_errors:
                    errors.append(f"[Epic] {err}")
                label = matched_game or child.name
                entries.append(
                    JunkEntry(
                        launcher=self.launcher,
                        entry_id=f"unreal-{child.name}",
                        display_name=f"Unreal Cache ({label})",
                        junk_type=JunkType.UNREAL_CACHE,
                        path=child,
                        size_bytes=size,
                        source_root=self.UNREAL_DIR,
                    )
                )
        return entries
