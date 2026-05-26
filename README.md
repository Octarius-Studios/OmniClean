<p align="center">
  <a href="#omniclean-game-edition-by-octarius-studios">English</a> |
  <a href="#omniclean-game-edition-by-octarius-studios---wersja-polska">Polski</a>
</p>

# OmniClean: Game Edition by Octarius Studios

> **An open-source utility tool designed to safely clean junk files (shader cache, crash logs, orphaned workshop items) left behind by Steam, Epic Games Store, and GOG Galaxy.**

OmniClean helps you reclaim disk space by detecting orphaned cache files, crash logs, and leftovers from uninstalled games — without manually digging through system folders.

---

## Key Features

- **Multi-drive scanning** — automatically discovers all Steam libraries (`libraryfolders.vdf`) and Epic/GOG folders across partitions
- **Smart game recognition** — resolves titles by AppID via the public Steam Store API, with a local name cache in `~/.omniclean/`
- **Unreal Engine & crash log support** — cleans `DerivedDataCache`, Epic Games Launcher crash dumps, and GOG Galaxy cache
- **Asynchronous operation** — scanning and cleanup run in a background worker thread; the UI stays responsive
- **Modern dark theme** — gaming-inspired dark UI (CustomTkinter) with result cards and platform badges

---

## Supported Platforms

| Platform | What we detect |
|----------|----------------|
| **Steam** | Orphaned Shader Cache and Workshop files |
| **Epic Games Store** | `.item` manifests, crash logs, Unreal Engine cache |
| **GOG Galaxy** | Launcher cache, logs in the `redist` folder |

---

## Quick Start for Developers

### Requirements

- Windows 10 / 11
- Python 3.10+ (the `py` launcher is recommended)

### Install & run

```powershell
git clone https://github.com/Octarius-Studios/OmniClean.git
cd OmniClean
py -m pip install -r requirements.txt
py main.py
```

### Build .exe (optional)

```powershell
py -m pip install -r requirements-build.txt
py build.py
```

Output: `dist\OmniClean.exe`

### Architecture (Provider Pattern)

```
omniclean/
├── providers/
│   ├── base.py            # BaseProvider — scan() / clean()
│   ├── steam_provider.py
│   ├── epic_provider.py
│   └── gog_provider.py
├── scanner.py             # Multi-provider orchestrator
├── ui.py                  # Graphical interface
└── paths.py               # ~/.omniclean/ — user data
```

---

## For Gamers

1. Open the **[Releases](https://github.com/Octarius-Studios/OmniClean/releases)** tab on GitHub.
2. Download the latest **`OmniClean.exe`** build.
3. Run it — **no installation**, no Python setup required.

> Close your launchers (Steam / Epic / GOG) before cleaning to avoid file locks.

---

## Safety & Logs

OmniClean runs **entirely locally** on your machine:

- **Does not collect** passwords, credentials, or personal data
- **Does not upload** your game library to third-party servers (except optional lookups to the public Steam Store API for game names by AppID)
- **Does not delete** anything without your explicit consent — every cleanup requires selecting items and confirming in a dialog

Before each cleanup, the app writes a **detailed log** to:

```
%USERPROFILE%\.omniclean\logs\
```

You always know what was removed and when.

---

## License

This project is released under the **MIT License** — see [LICENSE](LICENSE) for details.

---

<p align="center">
  <strong>Octarius Studios</strong> · OmniClean: Game Edition · 2026
</p>

---

# OmniClean: Game Edition by Octarius Studios - Wersja Polska

> **Open-source’owy program narzędziowy do bezpiecznego oczyszczania dysków ze śmieci pozostawionych przez Steam, Epic Games Store oraz GOG Galaxy.**

OmniClean pomaga odzyskać miejsce na dysku, wykrywając osierocone pliki cache, logi crashów i pozostałości po odinstalowanych grach — bez grzebania w folderach systemowych na własną rękę.

---

## Kluczowe funkcje

- **Skanowanie wielu dysków** — automatyczne wykrywanie wszystkich bibliotek Steam (`libraryfolders.vdf`) oraz folderów Epic i GOG na różnych partycjach
- **Inteligentne rozpoznawanie gier** — identyfikacja tytułów po AppID (Steam Store API) z lokalnym cache nazw w `~/.omniclean/`
- **Obsługa logów Unreal Engine i crashów Epic/GOG** — czyszczenie m.in. `DerivedDataCache`, logów awarii Epic Games Launcher oraz cache Galaxy
- **Asynchroniczne działanie** — skanowanie i usuwanie w wątku roboczym; interfejs pozostaje płynny i responsywny
- **Nowoczesny Dark Theme** — ciemny motyw inspirowany stylistyką gamingową (CustomTkinter), czytelne karty wyników i etykiety platform

---

## Obsługiwane platformy

| Platforma | Co wykrywamy |
|-----------|----------------|
| **Steam** | Osierocone Shader Cache i pliki Workshop |
| **Epic Games Store** | Manifesty `.item`, logi crashów, cache silnika Unreal |
| **GOG Galaxy** | Cache launchera, logi w folderze `redist` |

---

## Dla deweloperów

### Wymagania

- Windows 10 / 11
- Python 3.10+ (zalecany launcher `py`)

### Instalacja i uruchomienie

```powershell
git clone https://github.com/Octarius-Studios/OmniClean.git
cd OmniClean
py -m pip install -r requirements.txt
py main.py
```

### Budowanie pliku .exe (opcjonalnie)

```powershell
py -m pip install -r requirements-build.txt
py build.py
```

Plik wynikowy: `dist\OmniClean.exe`

### Architektura (Provider Pattern)

```
omniclean/
├── providers/
│   ├── base.py            # BaseProvider — scan() / clean()
│   ├── steam_provider.py
│   ├── epic_provider.py
│   └── gog_provider.py
├── scanner.py             # Orkiestrator wielu providerów
├── ui.py                  # Interfejs graficzny
└── paths.py               # ~/.omniclean/ — dane użytkownika
```

---

## Dla graczy

1. Wejdź w zakładkę **[Releases](https://github.com/Octarius-Studios/OmniClean/releases)** na GitHubie.
2. Pobierz najnowszy plik **`OmniClean.exe`**.
3. Uruchom go — **bez instalacji**, bez konfiguracji Pythona.

> Zamknij launchery (Steam / Epic / GOG) przed czyszczeniem, aby uniknąć blokady plików.

---

## Bezpieczeństwo i logi

OmniClean działa **w całości lokalnie** na Twoim komputerze:

- **Nie zbiera** haseł, danych logowania ani danych osobowych
- **Nie wysyła** listy Twoich gier na zewnętrzne serwery (poza opcjonalnym zapytaniem do publicznego Steam Store API w celu pobrania nazwy gry po AppID)
- **Nie usuwa** niczego bez Twojej wyraźnej zgody — każda operacja wymaga zaznaczenia pozycji i potwierdzenia w oknie dialogowym

Przed każdym czyszczeniem aplikacja tworzy **szczegółowy log** w katalogu:

```
%USERPROFILE%\.omniclean\logs\
```

Dzięki temu zawsze wiesz, co zostało usunięte i kiedy.

---

## Licencja

Projekt jest udostępniany na licencji **MIT** — szczegóły w pliku [LICENSE](LICENSE).

---

<p align="center">
  <strong>Octarius Studios</strong> · OmniClean: Game Edition · 2026
</p>
