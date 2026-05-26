"""Abstrakcyjna klasa bazowa dla providerów launcherów."""

from __future__ import annotations

from abc import ABC, abstractmethod

from omniclean.cleanup import CleanupResult, cleanup_entries
from omniclean.models import JunkEntry, Launcher, ProviderScanResult
from omniclean.name_cache import NameCache


class BaseProvider(ABC):
    """Interfejs providera: skanowanie i czyszczenie śmieci jednej platformy."""

    @property
    @abstractmethod
    def launcher(self) -> Launcher:
        """Identyfikator platformy (Steam, Epic, GOG)."""

    @property
    def platform_name(self) -> str:
        return self.launcher.value

    @abstractmethod
    def is_detected(self) -> bool:
        """Czy platforma jest zainstalowana / wykrywalna na tym komputerze."""

    @abstractmethod
    def scan(self, name_cache: NameCache) -> ProviderScanResult:
        """Skanuje dysk i zwraca listę wpisów do usunięcia."""

    def clean(self, entries: list[JunkEntry]) -> CleanupResult:
        """Usuwa wpisy należące do tej platformy."""
        platform_entries = [entry for entry in entries if entry.launcher == self.launcher]
        return cleanup_entries(platform_entries)
