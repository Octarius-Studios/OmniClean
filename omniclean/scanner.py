"""Orkiestrator skanowania wielu providerów launcherów."""

from __future__ import annotations

from pathlib import Path

from omniclean.models import JunkEntry, ScanResult
from omniclean.name_cache import NameCache
from omniclean.providers.base import BaseProvider
from omniclean.providers.epic_provider import EpicProvider
from omniclean.providers.gog_provider import GOGProvider
from omniclean.providers.steam_provider import SteamProvider


def build_providers(steam_path: Path | None = None) -> list[BaseProvider]:
    return [
        SteamProvider(steam_path),
        EpicProvider(),
        GOGProvider(),
    ]


def scan_all(name_cache: NameCache, steam_path: Path | None = None) -> ScanResult:
    """Skanuje wszystkie wykryte platformy i agreguje wyniki."""
    providers = build_providers(steam_path)

    all_entries: list[JunkEntry] = []
    warnings: list[str] = []
    errors: list[str] = []
    detected_platforms: list[str] = []
    provider_results = []
    installed_total = 0

    for provider in providers:
        result = provider.scan(name_cache)
        provider_results.append(result)

        if result.detected:
            detected_platforms.append(provider.platform_name)
            installed_total += result.installed_count

        all_entries.extend(result.entries)
        warnings.extend(result.warnings)
        errors.extend(result.errors)

    name_cache.save()

    all_entries.sort(
        key=lambda e: (
            e.launcher.value,
            e.source_root.drive.lower(),
            -e.size_bytes,
            e.display_name.lower(),
        )
    )

    return ScanResult(
        entries=all_entries,
        detected_platforms=sorted(set(detected_platforms)),
        warnings=warnings,
        errors=errors,
        installed_games_total=installed_total,
        provider_results=provider_results,
    )
