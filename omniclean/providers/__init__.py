"""Rejestr providerów launcherów."""

from omniclean.providers.base import BaseProvider
from omniclean.providers.epic_provider import EpicProvider
from omniclean.providers.gog_provider import GOGProvider
from omniclean.providers.steam_provider import SteamProvider

__all__ = [
    "BaseProvider",
    "EpicProvider",
    "GOGProvider",
    "SteamProvider",
]
