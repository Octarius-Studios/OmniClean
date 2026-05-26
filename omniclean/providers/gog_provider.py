"""Provider GOG Galaxy — cache launchera i logi redist."""

from __future__ import annotations

from pathlib import Path

from omniclean.models import JunkEntry, JunkType, Launcher, ProviderScanResult
from omniclean.name_cache import NameCache
from omniclean.providers.base import BaseProvider
from omniclean.utils import folder_size, local_appdata, program_data


class GOGProvider(BaseProvider):
    CACHE_DIR = local_appdata() / "GOG.com" / "Galaxy" / "cache"
    REDIST_DIR = program_data() / "GOG.com" / "Galaxy" / "redist"

    @property
    def launcher(self) -> Launcher:
        return Launcher.GOG

    def is_detected(self) -> bool:
        return self.CACHE_DIR.is_dir() or self.REDIST_DIR.is_dir()

    def scan(self, name_cache: NameCache) -> ProviderScanResult:
        del name_cache
        warnings: list[str] = []
        errors: list[str] = []
        entries: list[JunkEntry] = []

        if not self.is_detected():
            return ProviderScanResult(
                launcher=self.launcher,
                detected=False,
            )

        entries.extend(self._scan_galaxy_cache(errors))
        entries.extend(self._scan_redist_logs(errors))

        return ProviderScanResult(
            launcher=self.launcher,
            detected=True,
            entries=entries,
            warnings=warnings,
            errors=errors,
            installed_count=0,
        )

    def _scan_galaxy_cache(self, errors: list[str]) -> list[JunkEntry]:
        entries: list[JunkEntry] = []
        if not self.CACHE_DIR.is_dir():
            return entries

        children = list(self.CACHE_DIR.iterdir())
        if not children:
            size, size_errors = folder_size(self.CACHE_DIR)
            for err in size_errors:
                errors.append(f"[GOG] {err}")
            if size > 0:
                entries.append(
                    JunkEntry(
                        launcher=self.launcher,
                        entry_id="galaxy-cache-root",
                        display_name="Galaxy Cache",
                        junk_type=JunkType.LAUNCHER_CACHE,
                        path=self.CACHE_DIR,
                        size_bytes=size,
                        source_root=self.CACHE_DIR,
                    )
                )
            return entries

        for child in children:
            size, size_errors = folder_size(child)
            for err in size_errors:
                errors.append(f"[GOG] {err}")
            if size == 0 and child.is_dir() and not any(child.iterdir()):
                continue
            entries.append(
                JunkEntry(
                    launcher=self.launcher,
                    entry_id=f"galaxy-cache-{child.name}",
                    display_name=f"Galaxy Cache ({child.name})",
                    junk_type=JunkType.LAUNCHER_CACHE,
                    path=child,
                    size_bytes=size,
                    source_root=self.CACHE_DIR,
                )
            )
        return entries

    def _scan_redist_logs(self, errors: list[str]) -> list[JunkEntry]:
        entries: list[JunkEntry] = []
        if not self.REDIST_DIR.is_dir():
            return entries

        log_targets = self._collect_log_paths(self.REDIST_DIR)
        if not log_targets:
            size, size_errors = folder_size(self.REDIST_DIR)
            for err in size_errors:
                errors.append(f"[GOG] {err}")
            if size > 0:
                entries.append(
                    JunkEntry(
                        launcher=self.launcher,
                        entry_id="galaxy-redist",
                        display_name="Galaxy Logi (redist)",
                        junk_type=JunkType.REDIST_LOG,
                        path=self.REDIST_DIR,
                        size_bytes=size,
                        source_root=self.REDIST_DIR,
                    )
                )
            return entries

        for target in log_targets:
            size, size_errors = folder_size(target)
            for err in size_errors:
                errors.append(f"[GOG] {err}")
            rel = target.relative_to(self.REDIST_DIR)
            entries.append(
                JunkEntry(
                    launcher=self.launcher,
                    entry_id=f"galaxy-redist-{rel}",
                    display_name=f"Galaxy Logi ({rel})",
                    junk_type=JunkType.REDIST_LOG,
                    path=target,
                    size_bytes=size,
                    source_root=self.REDIST_DIR,
                )
            )
        return entries

    def _collect_log_paths(self, root: Path) -> list[Path]:
        targets: list[Path] = []
        for path in root.rglob("*"):
            if not path.is_file():
                continue
            suffix = path.suffix.lower()
            if suffix in {".log", ".txt", ".dmp", ".crash"} or "crash" in path.name.lower():
                targets.append(path)
        return targets
