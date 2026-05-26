"""Lokalna pamięć podręczna nazw gier (AppID -> nazwa) z uzupełnianiem przez API Steam."""

from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from collections.abc import Iterable
from pathlib import Path

from steampurge.paths import user_cache_file

STEAM_APPDETAILS_URL = "https://store.steampowered.com/api/appdetails?appids={appid}"
REQUEST_TIMEOUT_SEC = 10
RATE_LIMIT_DELAY_SEC = 0.2


def unknown_game_name(appid: str) -> str:
    return f"Nieznana gra (AppID: {appid})"


class NameCache:
    def __init__(self, cache_file: Path | None = None) -> None:
        self.cache_file = cache_file or user_cache_file()
        self._data: dict[str, str] = {}
        self._load()

    def _load(self) -> None:
        if not self.cache_file.is_file():
            return
        try:
            self._data = json.loads(self.cache_file.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            self._data = {}

    def save(self) -> None:
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)
        self.cache_file.write_text(
            json.dumps(self._data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def remember(self, appid: str, name: str) -> None:
        if appid and name:
            self._data[appid] = name

    def remember_many(self, mapping: dict[str, str]) -> None:
        for appid, name in mapping.items():
            self.remember(appid, name)

    def get(self, appid: str) -> str | None:
        return self._data.get(appid)

    def display_name(self, appid: str) -> str:
        cached = self.get(appid)
        if cached:
            return cached
        return unknown_game_name(appid)

    def resolve_missing(self, appids: Iterable[str]) -> None:
        """Pobiera brakujące nazwy z API Steam (z opóźnieniem między zapytaniami)."""
        missing: list[str] = []
        seen: set[str] = set()
        for appid in appids:
            if not appid or appid in seen:
                continue
            seen.add(appid)
            if not self.get(appid):
                missing.append(appid)

        for index, appid in enumerate(missing):
            name = self._fetch_name_from_steam(appid)
            self.remember(appid, name if name else unknown_game_name(appid))
            if index < len(missing) - 1:
                time.sleep(RATE_LIMIT_DELAY_SEC)

    def _fetch_name_from_steam(self, appid: str) -> str | None:
        url = STEAM_APPDETAILS_URL.format(appid=appid)
        request = urllib.request.Request(
            url,
            headers={"User-Agent": "SteamPurge/1.0"},
        )
        try:
            with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SEC) as response:
                raw = response.read().decode("utf-8", errors="replace")
        except urllib.error.URLError:
            return None
        except TimeoutError:
            return None
        except OSError:
            return None

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError:
            return None

        return self._parse_appdetails_response(payload, appid)

    @staticmethod
    def _parse_appdetails_response(payload: object, appid: str) -> str | None:
        if not isinstance(payload, dict):
            return None

        entry = payload.get(appid)
        if not isinstance(entry, dict):
            return None
        if not entry.get("success"):
            return None

        data = entry.get("data")
        if not isinstance(data, dict):
            return None

        name = data.get("name")
        if isinstance(name, str) and name.strip():
            return name.strip()
        return None
