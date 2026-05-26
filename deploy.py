"""
OmniClean — automatyczny deploy: build .exe + przygotowanie repozytorium Git.

Użycie:
    py deploy.py

Skrypt NIE wykonuje git push — tylko wyświetla instrukcję na końcu.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
EXE_PATH = ROOT / "dist" / "OmniClean.exe"
BUILD_SCRIPT = ROOT / "build.py"
REMOTE_URL = "https://github.com/Octarius-Studios/OmniClean.git"
COMMIT_MESSAGE = "Initial commit - OmniClean v1.0.0-beta by Octarius Studios"

GITIGNORE_CONTENT = """\
build/
dist/
__pycache__/
*.pyc
.venv/
.idea/
.vscode/
.omniclean/
"""


class DeployError(Exception):
    """Błąd krytyczny zatrzymujący deploy."""


def log(step: str, message: str) -> None:
    print(f"\n[{step}] {message}")


def run_command(
    args: list[str],
    *,
    cwd: Path | None = None,
    check: bool = True,
) -> subprocess.CompletedProcess[str]:
    display = " ".join(args)
    print(f"  → {display}")
    try:
        result = subprocess.run(
            args,
            cwd=cwd or ROOT,
            text=True,
            capture_output=True,
            check=False,
        )
    except FileNotFoundError as exc:
        raise DeployError(f"Nie znaleziono polecenia: {args[0]}") from exc

    if check and result.returncode != 0:
        stderr = (result.stderr or result.stdout or "").strip()
        raise DeployError(stderr or f"Polecenie zakończyło się kodem {result.returncode}.")
    return result


def ensure_git_available() -> None:
    log("0/5", "Sprawdzanie instalacji Git…")
    run_command(["git", "--version"])


def run_build() -> None:
    log("1/5", "Budowanie OmniClean.exe…")
    if not BUILD_SCRIPT.is_file():
        raise DeployError(f"Brak pliku build.py w: {ROOT}")

    result = subprocess.run(
        [sys.executable, str(BUILD_SCRIPT)],
        cwd=ROOT,
        check=False,
    )
    if result.returncode != 0:
        raise DeployError("Build nie powiódł się. Sprawdź logi PyInstaller powyżej.")

    if not EXE_PATH.is_file():
        raise DeployError(
            f"Po buildzie nie znaleziono pliku: {EXE_PATH}\n"
            "Upewnij się, że PyInstaller jest zainstalowany:\n"
            "  py -m pip install -r requirements-build.txt"
        )

    size_mb = EXE_PATH.stat().st_size / (1024 * 1024)
    print(f"  ✓ Utworzono: {EXE_PATH} ({size_mb:.1f} MB)")


def ensure_gitignore() -> None:
    log("2/5", "Tworzenie / aktualizacja .gitignore…")
    gitignore_path = ROOT / ".gitignore"
    gitignore_path.write_text(GITIGNORE_CONTENT, encoding="utf-8")
    print(f"  ✓ Zapisano: {gitignore_path}")


def ensure_git_repo() -> None:
    log("3/5", "Inicjalizacja repozytorium Git…")
    git_dir = ROOT / ".git"
    if git_dir.exists():
        print("  ✓ Repozytorium Git już istnieje — pomijam git init.")
        return

    run_command(["git", "init"], cwd=ROOT)
    print("  ✓ Wykonano: git init")


def ensure_remote_origin() -> None:
    log("4/5", "Konfiguracja zdalnego repozytorium (origin)…")
    result = run_command(["git", "remote"], check=False)
    remotes = [line.strip() for line in (result.stdout or "").splitlines() if line.strip()]

    if "origin" in remotes:
        url_result = run_command(["git", "remote", "get-url", "origin"], check=False)
        current_url = (url_result.stdout or "").strip()
        if current_url == REMOTE_URL:
            print(f"  ✓ Remote origin już ustawiony: {current_url}")
        else:
            print(f"  ⚠ origin istnieje z innym URL: {current_url}")
            print(f"    Oczekiwany URL: {REMOTE_URL}")
            print("    Nie zmieniam istniejącego remote — zrób to ręcznie, jeśli potrzeba.")
        return

    run_command(["git", "remote", "add", "origin", REMOTE_URL])
    print(f"  ✓ Dodano remote origin: {REMOTE_URL}")


def create_initial_commit() -> None:
    log("5/5", "Przygotowanie commita…")
    run_command(["git", "add", "."])

    status = run_command(["git", "status", "--porcelain"], check=False)
    if not (status.stdout or "").strip():
        print("  ⚠ Brak zmian do zacommitowania (working tree clean).")
        return

    commit = run_command(
        ["git", "commit", "-m", COMMIT_MESSAGE],
        check=False,
    )
    if commit.returncode == 0:
        print(f"  ✓ Commit utworzony: {COMMIT_MESSAGE}")
        return

    output = ((commit.stderr or "") + (commit.stdout or "")).strip()
    if "nothing to commit" in output.lower():
        print("  ⚠ Nic do commita — repozytorium jest już aktualne.")
        return

    raise DeployError(
        "Nie udało się utworzyć commita.\n"
        f"{output}\n\n"
        "Upewnij się, że Git ma skonfigurowane user.name i user.email:\n"
        '  git config user.name "Twoje Imię"\n'
        '  git config user.email "twoj@email.com"'
    )


def print_final_instructions() -> None:
    border = "=" * 62
    print(f"\n{border}")
    print("  DEPLOY ZAKOŃCZONY POMYŚLNIE")
    print(border)
    print("\nPlik .exe jest w folderze dist/ (ignorowany przez Git — to poprawne).")
    print("Kod źródłowy, README i LICENSE są gotowe do wysłania na GitHub.\n")
    print("Wykonaj poniższe polecenia ręcznie, aby opublikować repozytorium:\n")
    print("  git branch -M main")
    print("  git push -u origin main")
    print("\nNastępnie na GitHubie:")
    print("  1. Wejdź w Releases → Create a new release")
    print("  2. Dołącz ręcznie plik dist\\OmniClean.exe jako asset release'u")
    print(f"\nRepozytorium: {REMOTE_URL}")
    print(border)


def main() -> int:
    print("OmniClean Deploy — Octarius Studios")
    print(f"Katalog projektu: {ROOT}")

    try:
        ensure_git_available()
        run_build()
        ensure_gitignore()
        ensure_git_repo()
        ensure_remote_origin()
        create_initial_commit()
        print_final_instructions()
        return 0
    except DeployError as exc:
        print(f"\n✗ BŁĄD DEPLOY: {exc}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n✗ Przerwano przez użytkownika.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    raise SystemExit(main())
