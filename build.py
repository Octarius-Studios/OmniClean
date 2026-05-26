"""
Buduje OmniClean jako pojedynczy plik .exe (PyInstaller).

Użycie:
    py -m pip install -r requirements-build.txt
    py build.py

Wynik: dist/OmniClean.exe
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
MAIN_SCRIPT = ROOT / "main.py"
DIST_DIR = ROOT / "dist"
BUILD_DIR = ROOT / "build"
SPEC_DIR = ROOT / "build"


def build() -> int:
    if not MAIN_SCRIPT.is_file():
        print(f"Nie znaleziono pliku wejściowego: {MAIN_SCRIPT}")
        return 1

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        str(MAIN_SCRIPT),
        "--name=OmniClean",
        "--onefile",
        "--noconsole",
        "--collect-all=customtkinter",
        "--noconfirm",
        "--clean",
        f"--distpath={DIST_DIR}",
        f"--workpath={BUILD_DIR}",
        f"--specpath={SPEC_DIR}",
        f"--paths={ROOT}",
    ]

    hidden_imports = [
        "omniclean",
        "omniclean.ui",
        "omniclean.scanner",
        "omniclean.cleanup",
        "omniclean.models",
        "omniclean.utils",
        "omniclean.name_cache",
        "omniclean.paths",
        "omniclean.steam_path",
        "omniclean.vdf",
        "omniclean.providers",
        "omniclean.providers.base",
        "omniclean.providers.steam_provider",
        "omniclean.providers.epic_provider",
        "omniclean.providers.gog_provider",
    ]
    for module in hidden_imports:
        cmd.append(f"--hidden-import={module}")

    print("Uruchamianie PyInstaller…")
    print(" ".join(cmd))
    result = subprocess.run(cmd, cwd=ROOT)
    if result.returncode == 0:
        print(f"\nGotowe: {DIST_DIR / 'OmniClean.exe'}")
    else:
        print("\nBudowanie nie powiodło się.", file=sys.stderr)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(build())
