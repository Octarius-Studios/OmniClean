"""Interfejs graficzny SteamPurge — ciemny motyw w stylistyce Steam."""

from __future__ import annotations

import threading
import tkinter.messagebox as messagebox
from pathlib import Path
from tkinter import filedialog
from typing import Callable

import customtkinter as ctk

from steampurge.cleanup import cleanup_entries
from steampurge.name_cache import NameCache
from steampurge.paths import configure_frozen_app, user_logs_dir
from steampurge.scanner import JunkType, OrphanedEntry, ScanResult, scan_orphaned
from steampurge.steam_path import find_steam_path


# —— Paleta kolorów Steam ——
COLOR_BG = "#171a21"
COLOR_PANEL = "#1b2838"
COLOR_CARD = "#2a475e"
COLOR_CARD_HOVER = "#3d5a73"
COLOR_TEXT = "#c7d5e0"
COLOR_TEXT_DIM = "#8f98a0"
COLOR_ACCENT = "#1a9fff"
COLOR_ACCENT_HOVER = "#66c0f4"
COLOR_DANGER = "#c23c2a"
COLOR_DANGER_HOVER = "#e35a4a"
COLOR_BADGE_SHADER = "#1a6ebb"
COLOR_BADGE_WORKSHOP = "#7b2cbf"
COLOR_SUCCESS = "#5ba32b"

ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")


def format_size(num_bytes: int) -> str:
    if num_bytes >= 1024 ** 3:
        return f"{num_bytes / (1024 ** 3):.2f} GB"
    if num_bytes >= 1024 ** 2:
        return f"{num_bytes / (1024 ** 2):.1f} MB"
    if num_bytes >= 1024:
        return f"{num_bytes / 1024:.1f} KB"
    return f"{num_bytes} B"


class ConfirmDialog(ctk.CTkToplevel):
    """Modalne okno potwierdzenia w stylu Steam."""

    def __init__(self, parent: ctk.CTk, title: str, message: str) -> None:
        super().__init__(parent)
        self.result = False

        self.title(title)
        self.configure(fg_color=COLOR_PANEL)
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()

        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text=title,
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLOR_TEXT,
        ).grid(row=0, column=0, padx=24, pady=(20, 8), sticky="w")

        ctk.CTkLabel(
            self,
            text=message,
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_DIM,
            wraplength=400,
            justify="left",
        ).grid(row=1, column=0, padx=24, pady=(0, 16), sticky="w")

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=2, column=0, padx=24, pady=(0, 20), sticky="e")

        ctk.CTkButton(
            buttons,
            text="Anuluj",
            width=110,
            fg_color=COLOR_CARD,
            hover_color=COLOR_CARD_HOVER,
            command=self._cancel,
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            buttons,
            text="Usuń",
            width=110,
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            command=self._confirm,
        ).pack(side="left")

        self.update_idletasks()
        x = parent.winfo_x() + (parent.winfo_width() - self.winfo_width()) // 2
        y = parent.winfo_y() + (parent.winfo_height() - self.winfo_height()) // 2
        self.geometry(f"+{x}+{y}")

        self.wait_window()

    def _confirm(self) -> None:
        self.result = True
        self.destroy()

    def _cancel(self) -> None:
        self.result = False
        self.destroy()


class TypeBadge(ctk.CTkLabel):
    """Kolorowa etykieta typu śmieci."""

    STYLES = {
        JunkType.SHADER_CACHE: (COLOR_BADGE_SHADER, "Shader Cache"),
        JunkType.WORKSHOP: (COLOR_BADGE_WORKSHOP, "Workshop"),
    }

    def __init__(self, master: ctk.CTkFrame, junk_type: JunkType) -> None:
        color, label = self.STYLES[junk_type]
        super().__init__(
            master,
            text=f"  {label}  ",
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=color,
            corner_radius=6,
            text_color="#ffffff",
        )


class OrphanRow:
    """Karta pojedynczego osieroconego wpisu na liście wyników."""

    def __init__(
        self,
        master: ctk.CTkScrollableFrame,
        entry: OrphanedEntry,
        on_toggle: Callable[[], None],
    ) -> None:
        self.entry = entry
        self.var = ctk.BooleanVar(value=True)

        self.frame = ctk.CTkFrame(
            master,
            fg_color=COLOR_CARD,
            corner_radius=10,
            border_width=1,
            border_color=("#3d5a73", "#1f3044"),
        )
        self.frame.grid_columnconfigure(1, weight=1)

        self.checkbox = ctk.CTkCheckBox(
            self.frame,
            text="",
            width=28,
            variable=self.var,
            command=on_toggle,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            border_color=COLOR_TEXT_DIM,
        )
        self.checkbox.grid(row=0, column=0, rowspan=2, padx=(14, 10), pady=14, sticky="n")

        title_frame = ctk.CTkFrame(self.frame, fg_color="transparent")
        title_frame.grid(row=0, column=1, sticky="ew", pady=(12, 2))
        title_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            title_frame,
            text=entry.display_name,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#ffffff",
            anchor="w",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            title_frame,
            text=f"AppID {entry.appid}",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_TEXT_DIM,
            anchor="w",
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        right_col = ctk.CTkFrame(self.frame, fg_color="transparent")
        right_col.grid(row=0, column=2, rowspan=2, padx=(8, 14), pady=12, sticky="ne")

        ctk.CTkLabel(
            right_col,
            text=entry.size_label,
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLOR_ACCENT_HOVER,
        ).pack(anchor="e")

        ctk.CTkLabel(
            right_col,
            text=f"[{entry.library_drive}]",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLOR_TEXT,
            fg_color=COLOR_PANEL,
            corner_radius=6,
        ).pack(anchor="e", pady=(6, 0))

        meta_frame = ctk.CTkFrame(self.frame, fg_color="transparent")
        meta_frame.grid(row=1, column=1, sticky="ew", pady=(0, 12))

        TypeBadge(meta_frame, entry.junk_type).pack(side="left")

        ctk.CTkLabel(
            meta_frame,
            text=entry.status,
            font=ctk.CTkFont(size=11),
            text_color=COLOR_TEXT_DIM,
        ).pack(side="left", padx=(10, 0))

    def is_selected(self) -> bool:
        return bool(self.var.get())

    def set_selected(self, value: bool) -> None:
        self.var.set(value)

    def grid(self, **kwargs) -> None:
        self.frame.grid(**kwargs)


class SteamPurgeApp(ctk.CTk):
    def __init__(self) -> None:
        super().__init__()

        self.title("SteamPurge")
        self.geometry("1020x760")
        self.minsize(900, 640)
        self.configure(fg_color=COLOR_BG)

        self.name_cache = NameCache()
        self.steam_path = find_steam_path()
        self.scan_result: ScanResult | None = None
        self.rows: list[OrphanRow] = []
        self._busy = False

        self._build_layout()
        self.after(300, self._auto_scan)

    def _build_layout(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        # —— Nagłówek aplikacji ——
        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=28, pady=(22, 10))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text="SteamPurge",
            font=ctk.CTkFont(family="Segoe UI", size=30, weight="bold"),
            text_color="#ffffff",
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header,
            text="Wyczyść osierocone Shader Cache i pliki Workshop po odinstalowanych grach.",
            font=ctk.CTkFont(size=13),
            text_color=COLOR_TEXT_DIM,
        ).grid(row=1, column=0, sticky="w", pady=(4, 0))

        # —— Górna sekcja: status ——
        self.status_panel = ctk.CTkFrame(
            self,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_CARD,
        )
        self.status_panel.grid(row=1, column=0, sticky="ew", padx=28, pady=(0, 12))
        self.status_panel.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self.status_panel,
            text="Status biblioteki",
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLOR_ACCENT_HOVER,
        ).grid(row=0, column=0, columnspan=3, padx=18, pady=(14, 8), sticky="w")

        ctk.CTkLabel(
            self.status_panel,
            text="Ścieżka Steam:",
            font=ctk.CTkFont(weight="bold"),
            text_color=COLOR_TEXT,
        ).grid(row=1, column=0, padx=18, pady=4, sticky="nw")

        self.steam_path_label = ctk.CTkLabel(
            self.status_panel,
            text=self._steam_path_text(),
            anchor="w",
            text_color=COLOR_TEXT_DIM,
            wraplength=520,
            justify="left",
        )
        self.steam_path_label.grid(row=1, column=1, padx=8, pady=4, sticky="ew")

        self.browse_btn = ctk.CTkButton(
            self.status_panel,
            text="Zmień folder",
            width=120,
            height=32,
            fg_color=COLOR_CARD,
            hover_color=COLOR_CARD_HOVER,
            command=self._browse_steam_path,
        )
        self.browse_btn.grid(row=1, column=2, padx=18, pady=4)

        ctk.CTkLabel(
            self.status_panel,
            text="Podsumowanie:",
            font=ctk.CTkFont(weight="bold"),
            text_color=COLOR_TEXT,
        ).grid(row=2, column=0, padx=18, pady=4, sticky="nw")

        self.games_label = ctk.CTkLabel(
            self.status_panel,
            text="Gry zainstalowane: —",
            anchor="w",
            text_color=COLOR_TEXT_DIM,
        )
        self.games_label.grid(row=2, column=1, padx=8, pady=2, sticky="w")

        ctk.CTkLabel(
            self.status_panel,
            text="Biblioteki (dyski):",
            font=ctk.CTkFont(weight="bold"),
            text_color=COLOR_TEXT,
        ).grid(row=3, column=0, padx=18, pady=(4, 12), sticky="nw")

        self.libraries_label = ctk.CTkLabel(
            self.status_panel,
            text="—",
            anchor="w",
            text_color=COLOR_TEXT_DIM,
            wraplength=520,
            justify="left",
        )
        self.libraries_label.grid(row=3, column=1, padx=8, pady=(4, 12), sticky="ew")

        self.scan_btn = ctk.CTkButton(
            self.status_panel,
            text="Skanuj dyski",
            width=140,
            height=36,
            font=ctk.CTkFont(size=14, weight="bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            command=self._start_scan,
        )
        self.scan_btn.grid(row=2, column=2, rowspan=2, padx=18, pady=8, sticky="e")

        self.progress_label = ctk.CTkLabel(
            self.status_panel,
            text="",
            font=ctk.CTkFont(size=12),
            text_color=COLOR_ACCENT_HOVER,
        )
        self.progress_label.grid(row=4, column=0, columnspan=3, padx=18, pady=(0, 4), sticky="w")

        self.progress = ctk.CTkProgressBar(
            self.status_panel,
            mode="indeterminate",
            progress_color=COLOR_ACCENT,
            fg_color=COLOR_CARD,
            height=8,
        )
        self.progress.grid(row=5, column=0, columnspan=3, padx=18, pady=(0, 14), sticky="ew")
        self.progress.grid_remove()
        self.progress_label.grid_remove()

        # —— Środkowa sekcja: wyniki ——
        results_panel = ctk.CTkFrame(
            self,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_CARD,
        )
        results_panel.grid(row=2, column=0, sticky="nsew", padx=28, pady=(0, 12))
        results_panel.grid_columnconfigure(0, weight=1)
        results_panel.grid_rowconfigure(1, weight=1)

        toolbar = ctk.CTkFrame(results_panel, fg_color="transparent")
        toolbar.grid(row=0, column=0, sticky="ew", padx=16, pady=(14, 8))
        toolbar.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            toolbar,
            text="Osierocone pliki",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color="#ffffff",
        ).grid(row=0, column=0, sticky="w")

        self.summary_label = ctk.CTkLabel(
            toolbar,
            text="Brak wyników — uruchom skanowanie.",
            text_color=COLOR_TEXT_DIM,
            font=ctk.CTkFont(size=12),
        )
        self.summary_label.grid(row=0, column=1, padx=12, sticky="e")

        self.select_all_var = ctk.BooleanVar(value=True)
        self.select_all_checkbox = ctk.CTkCheckBox(
            toolbar,
            text="Zaznacz wszystkie",
            variable=self.select_all_var,
            command=self._toggle_select_all,
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
        )
        self.select_all_checkbox.grid(row=0, column=2, sticky="e")

        self.scroll = ctk.CTkScrollableFrame(
            results_panel,
            fg_color=COLOR_BG,
            corner_radius=8,
            scrollbar_button_color=COLOR_CARD,
            scrollbar_button_hover_color=COLOR_CARD_HOVER,
        )
        self.scroll.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 16))
        self.scroll.grid_columnconfigure(0, weight=1)

        self.empty_label = ctk.CTkLabel(
            self.scroll,
            text="Kliknij „Skanuj dyski”, aby wyszukać osierocone foldery.",
            text_color=COLOR_TEXT_DIM,
            font=ctk.CTkFont(size=13),
        )
        self.empty_label.grid(row=0, column=0, padx=20, pady=40)

        # —— Dolna sekcja: akcje ——
        actions_panel = ctk.CTkFrame(
            self,
            fg_color=COLOR_PANEL,
            corner_radius=12,
            border_width=1,
            border_color=COLOR_CARD,
        )
        actions_panel.grid(row=3, column=0, sticky="ew", padx=28, pady=(0, 24))
        actions_panel.grid_columnconfigure(0, weight=1)

        self.selection_counter = ctk.CTkLabel(
            actions_panel,
            text="Zaznaczono: 0 plików o łącznej wadze 0 B",
            font=ctk.CTkFont(size=14),
            text_color=COLOR_TEXT,
        )
        self.selection_counter.grid(row=0, column=0, padx=20, pady=(16, 12), sticky="w")

        self.clean_btn = ctk.CTkButton(
            actions_panel,
            text="WYCZYŚĆ ZAZNACZONE",
            height=48,
            font=ctk.CTkFont(size=16, weight="bold"),
            fg_color=COLOR_DANGER,
            hover_color=COLOR_DANGER_HOVER,
            command=self._start_cleanup,
            state="disabled",
        )
        self.clean_btn.grid(row=1, column=0, padx=20, pady=(0, 18), sticky="ew")

    def _steam_path_text(self) -> str:
        if self.steam_path:
            return str(self.steam_path)
        return "Nie wykryto — wybierz folder Steam ręcznie."

    def _browse_steam_path(self) -> None:
        selected = filedialog.askdirectory(title="Wybierz folder Steam")
        if not selected:
            return
        path = Path(selected)
        if not (path / "steam.exe").is_file():
            messagebox.showerror(
                "Nieprawidłowy folder",
                "Wybrany folder nie zawiera pliku steam.exe.",
            )
            return
        self.steam_path = path
        self.steam_path_label.configure(text=str(path))
        self._start_scan()

    def _set_busy(self, busy: bool, message: str) -> None:
        self._busy = busy
        interactive_state = "disabled" if busy else "normal"

        self.scan_btn.configure(state=interactive_state)
        self.browse_btn.configure(state=interactive_state)
        self.select_all_checkbox.configure(state=interactive_state)

        if busy:
            self.clean_btn.configure(state="disabled")
            self.progress.grid()
            self.progress_label.grid()
            self.progress_label.configure(text=message)
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.grid_remove()
            self.progress_label.grid_remove()
            self._update_selection_ui()

    def _update_status_panel(self, result: ScanResult | None = None) -> None:
        if result is None:
            self.games_label.configure(text="Gry zainstalowane: —")
            self.libraries_label.configure(text="—")
            return

        drives = sorted({lib.drive or lib.anchor for lib in result.library_paths}) or ["—"]
        lib_lines = [
            f"• {lib}  [{lib.drive or '?'}]" for lib in result.library_paths
        ] or ["Brak wykrytych bibliotek"]
        orphaned_count = len(result.orphaned)

        self.games_label.configure(
            text=(
                f"Gry zainstalowane: {len(result.installed_appids)}  |  "
                f"Osierocone wpisy: {orphaned_count}"
            )
        )
        self.libraries_label.configure(text="\n".join(lib_lines))

    def _get_selected_stats(self) -> tuple[int, int]:
        selected = [row for row in self.rows if row.is_selected()]
        total_bytes = sum(row.entry.size_bytes for row in selected)
        return len(selected), total_bytes

    def _update_selection_ui(self) -> None:
        count, total_bytes = self._get_selected_stats()
        self.selection_counter.configure(
            text=f"Zaznaczono: {count} plików o łącznej wadze {format_size(total_bytes)}"
        )

        if self._busy:
            return

        has_selection = count > 0 and bool(self.rows)
        self.clean_btn.configure(state="normal" if has_selection else "disabled")

        if self.rows:
            all_selected = count == len(self.rows)
            self.select_all_var.set(all_selected)

    def _auto_scan(self) -> None:
        if self.steam_path:
            self._start_scan()

    def _start_scan(self) -> None:
        if self._busy:
            return
        if not self.steam_path:
            messagebox.showwarning(
                "Brak Steam",
                "Nie znaleziono instalacji Steam. Wybierz folder ręcznie.",
            )
            return

        self._set_busy(True, "Skanowanie w toku…")

        def worker() -> None:
            try:
                result = scan_orphaned(self.steam_path, self.name_cache)
                self.after(0, lambda: self._on_scan_done(result, None))
            except Exception as exc:  # noqa: BLE001
                self.after(0, lambda: self._on_scan_done(None, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_scan_done(self, result: ScanResult | None, error: str | None) -> None:
        self._set_busy(False, "")
        if error:
            messagebox.showerror("Błąd skanowania", error)
            return
        assert result is not None
        self.scan_result = result
        self._render_results(result)

        if result.warnings:
            messagebox.showwarning("Ostrzeżenie", "\n\n".join(result.warnings))
        if result.errors:
            preview = "\n".join(result.errors[:8])
            if len(result.errors) > 8:
                preview += f"\n… i {len(result.errors) - 8} więcej."
            messagebox.showwarning(
                "Problemy podczas skanowania",
                "Niektóre pliki były niedostępne:\n\n" + preview,
            )

    def _clear_rows(self) -> None:
        for row in self.rows:
            row.frame.destroy()
        self.rows.clear()

    def _render_results(self, result: ScanResult) -> None:
        self._clear_rows()
        self.empty_label.grid_remove()
        self._update_status_panel(result)

        if not result.orphaned:
            self.empty_label.configure(
                text="Nie znaleziono osieroconych folderów.\nWszystkie biblioteki wyglądają na czyste."
            )
            self.empty_label.grid(row=0, column=0, padx=20, pady=40)
            self.summary_label.configure(text="0 pozycji • 0 B do zwolnienia")
            self._update_selection_ui()
            return

        total_text = format_size(result.total_orphaned_bytes)
        self.summary_label.configure(
            text=f"{len(result.orphaned)} pozycji • {total_text} do zwolnienia"
        )

        for index, entry in enumerate(result.orphaned):
            row = OrphanRow(self.scroll, entry, self._update_selection_ui)
            row.grid(row=index, column=0, sticky="ew", pady=5, padx=2)
            self.rows.append(row)

        self.select_all_var.set(True)
        self._update_selection_ui()

    def _toggle_select_all(self) -> None:
        if self._busy:
            return
        value = self.select_all_var.get()
        for row in self.rows:
            row.set_selected(value)
        self._update_selection_ui()

    def _start_cleanup(self) -> None:
        if self._busy:
            return

        selected_entries = [row.entry for row in self.rows if row.is_selected()]
        if not selected_entries:
            messagebox.showinfo(
                "Brak zaznaczenia",
                "Zaznacz co najmniej jeden folder do usunięcia.",
            )
            return

        total_bytes = sum(entry.size_bytes for entry in selected_entries)
        count = len(selected_entries)

        dialog = ConfirmDialog(
            self,
            title="Potwierdź usunięcie",
            message=(
                f"Czy na pewno chcesz usunąć {count} plików "
                f"({format_size(total_bytes)})?\n\n"
                "Tej operacji nie da się cofnąć.\n"
                f"Zostanie zapisany log w:\n{user_logs_dir()}"
            ),
        )
        if not dialog.result:
            return

        self._set_busy(True, "Czyszczenie w toku…")

        def worker() -> None:
            try:
                result = cleanup_entries(selected_entries)
                self.after(0, lambda: self._on_cleanup_done(result, None))
            except Exception as exc:  # noqa: BLE001
                self.after(0, lambda: self._on_cleanup_done(None, str(exc)))

        threading.Thread(target=worker, daemon=True).start()

    def _on_cleanup_done(self, result, error: str | None) -> None:
        self._set_busy(False, "")
        if error:
            messagebox.showerror("Błąd czyszczenia", error)
            return

        assert result is not None
        message = (
            f"Usunięto {len(result.deleted)} folder(ów).\n"
            f"Log zapisano w:\n{result.log_file}"
        )
        if result.failed:
            message += f"\n\nNie udało się usunąć {len(result.failed)} pozycji."
        messagebox.showinfo("Gotowe", message)
        self._start_scan()


def run_app() -> None:
    configure_frozen_app()
    app = SteamPurgeApp()
    app.mainloop()
