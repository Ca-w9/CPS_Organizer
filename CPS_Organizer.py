"""Graphical user interface (Tkinter) for File Organizer."""

from __future__ import annotations

import os
import subprocess
import sys
import tkinter as tk
from collections import Counter
from pathlib import Path
from tkinter import filedialog, messagebox, ttk
from typing import Dict, Tuple

from organizer import (
    DEFAULT_CATEGORIES,
    DEFAULT_OUTPUT_SUBDIR,
    FALLBACK_CATEGORY,
    organize_directory,
)


class FileOrganizerApp:
    """Tkinter desktop app for choosing a folder, categories, and organizing files."""

    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("File Organizer — Òganizatè Fichye")
        self.root.geometry("800x620")
        self.root.minsize(660, 520)

        self.target_var = tk.StringVar(value=str(Path.home() / "Downloads"))
        self.subdir_var = tk.StringVar(value=DEFAULT_OUTPUT_SUBDIR)
        self.status_var = tk.StringVar(value="Pare. Chwazi yon dosye epi klike sou 'Wè anvan'.")
        self.progress_var = tk.StringVar(value="0 / 0 (0%)")
        self.include_others_var = tk.BooleanVar(value=True)
        self.category_vars: Dict[str, tk.BooleanVar] = {
            name: tk.BooleanVar(value=True) for name in DEFAULT_CATEGORIES
        }

        self._watching = False
        self._watch_job: str | None = None

        self._build_ui()

    def _build_ui(self) -> None:
        container = ttk.Frame(self.root, padding=14)
        container.pack(fill=tk.BOTH, expand=True)

        # Folder selection row
        folder_frame = ttk.LabelFrame(container, text="1. Chwazi dosye pou òganize", padding=10)
        folder_frame.pack(fill=tk.X, pady=(0, 10))

        top_row = ttk.Frame(folder_frame)
        top_row.pack(fill=tk.X)

        entry = ttk.Entry(top_row, textvariable=self.target_var)
        entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))

        open_btn = ttk.Button(top_row, text="Louvri dosye a", command=self._open_target_folder)
        open_btn.pack(side=tk.RIGHT, padx=(6, 0))

        browse_btn = ttk.Button(top_row, text="Chwazi dosye...", command=self._browse_folder)
        browse_btn.pack(side=tk.RIGHT)

        subdir_row = ttk.Frame(folder_frame)
        subdir_row.pack(fill=tk.X, pady=(8, 0))
        ttk.Label(subdir_row, text="Dosye paran pou kategori yo:").pack(side=tk.LEFT, padx=(0, 8))
        ttk.Entry(subdir_row, textvariable=self.subdir_var, width=28).pack(side=tk.LEFT)
        ttk.Label(subdir_row, text="(kite l vid si w vle mete yo dirèk)").pack(
            side=tk.LEFT, padx=(8, 0)
        )

        # Category checkboxes
        cat_frame = ttk.LabelFrame(container, text="2. Chwazi kategori ou vle òganize yo", padding=10)
        cat_frame.pack(fill=tk.X, pady=(0, 10))

        checks_grid = ttk.Frame(cat_frame)
        checks_grid.pack(fill=tk.X)

        all_items = list(self.category_vars.items())
        for idx, (name, var) in enumerate(all_items):
            cb = ttk.Checkbutton(checks_grid, text=name, variable=var)
            cb.grid(row=idx // 4, column=idx % 4, sticky=tk.W, padx=10, pady=3)

        others_cb = ttk.Checkbutton(
            checks_grid, text=FALLBACK_CATEGORY, variable=self.include_others_var
        )
        others_idx = len(all_items)
        others_cb.grid(row=others_idx // 4, column=others_idx % 4, sticky=tk.W, padx=10, pady=3)

        # Action buttons
        btn_frame = ttk.Frame(container)
        btn_frame.pack(fill=tk.X, pady=(0, 10))

        self.preview_btn = ttk.Button(
            btn_frame, text="Wè anvan (Preview)", command=self.run_preview
        )
        self.preview_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.organize_btn = ttk.Button(
            btn_frame, text="Òganize kounye a", command=self.run_organize
        )
        self.organize_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.watch_btn = ttk.Button(
            btn_frame, text="Kòmanse Siveye (Auto)", command=self.toggle_watch
        )
        self.watch_btn.pack(side=tk.LEFT)

        # Progress bar
        progress_frame = ttk.Frame(container)
        progress_frame.pack(fill=tk.X, pady=(0, 10))

        self.progress_bar = ttk.Progressbar(progress_frame, mode="determinate")
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        progress_label = ttk.Label(progress_frame, textvariable=self.progress_var, width=16, anchor=tk.E)
        progress_label.pack(side=tk.RIGHT)

        # Results table
        table_frame = ttk.LabelFrame(container, text="Rezilta / Apèsi", padding=8)
        table_frame.pack(fill=tk.BOTH, expand=True)

        columns = ("file", "destination", "status")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings")
        self.tree.heading("file", text="Fichye")
        self.tree.heading("destination", text="Destinasyon")
        self.tree.heading("status", text="Eta")
        self.tree.column("file", width=260, anchor=tk.W)
        self.tree.column("destination", width=330, anchor=tk.W)
        self.tree.column("status", width=110, anchor=tk.CENTER)

        scrollbar = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)

        self.tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        # Status bar
        status_label = ttk.Label(
            container, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W, padding=(6, 4)
        )
        status_label.pack(fill=tk.X, pady=(10, 0))

    def _browse_folder(self) -> None:
        chosen = filedialog.askdirectory(initialdir=self.target_var.get() or str(Path.home()))
        if chosen:
            self.target_var.set(chosen)
            self.run_preview()

    def _open_target_folder(self) -> None:
        target = Path(self.target_var.get()).expanduser()
        if not target.exists() or not target.is_dir():
            messagebox.showerror("Erè", f"Dosye a pa egziste:\n{target}")
            return
        if sys.platform == "win32":
            os.startfile(target)
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])

    def _selected_categories(self) -> Dict[str, Tuple[str, ...]]:
        return {
            name: exts
            for name, exts in DEFAULT_CATEGORIES.items()
            if self.category_vars[name].get()
        }

    def _selected_fallback(self) -> str | None:
        return FALLBACK_CATEGORY if self.include_others_var.get() else None

    def _selected_subdir(self) -> str | None:
        value = self.subdir_var.get().strip()
        return value if value else None

    def _format_dest(self, target: Path, dst: Path) -> str:
        try:
            return dst.relative_to(target).as_posix()
        except ValueError:
            return f"{dst.parent.name}/{dst.name}"

    def _clear_table(self) -> None:
        for row in self.tree.get_children():
            self.tree.delete(row)

    def _populate_table(
        self, target: Path, actions: list[tuple[Path, Path]], status_label: str
    ) -> None:
        self._clear_table()
        for src, dst in actions:
            self.tree.insert(
                "", tk.END, values=(src.name, self._format_dest(target, dst), status_label)
            )

    def _set_progress(self, current: int, total: int) -> None:
        if total <= 0:
            self.progress_bar["maximum"] = 1
            self.progress_bar["value"] = 0
            self.progress_var.set("0 / 0 (0%)")
        else:
            self.progress_bar["maximum"] = total
            self.progress_bar["value"] = current
            percent = int((current / total) * 100)
            self.progress_var.set(f"{current} / {total} ({percent}%)")

    def _set_buttons_enabled(self, enabled: bool) -> None:
        state = tk.NORMAL if enabled else tk.DISABLED
        self.preview_btn.config(state=state)
        self.organize_btn.config(state=state)
        self.watch_btn.config(state=state)

    def run_preview(self) -> None:
        target = Path(self.target_var.get()).expanduser()
        try:
            actions = organize_directory(
                target_dir=target,
                categories=self._selected_categories(),
                dry_run=True,
                fallback_category=self._selected_fallback(),
                output_subdir=self._selected_subdir(),
            )
        except FileNotFoundError:
            messagebox.showerror("Erè", f"Dosye a pa egziste:\n{target}")
            return

        self._set_progress(0, len(actions))
        self._populate_table(target, actions, "Apèsi")
        if actions:
            self.status_var.set(f"Apèsi: {len(actions)} fichye pare pou òganize.")
        else:
            self.status_var.set("Pa gen okenn fichye pou òganize ak kategori sa yo.")

    def run_organize(self) -> None:
        target = Path(self.target_var.get()).expanduser().resolve()
        categories = self._selected_categories()
        fallback = self._selected_fallback()
        subdir = self._selected_subdir()

        try:
            preview = organize_directory(
                target_dir=target,
                categories=categories,
                dry_run=True,
                fallback_category=fallback,
                output_subdir=subdir,
            )
        except FileNotFoundError:
            messagebox.showerror("Erè", f"Dosye a pa egziste:\n{target}")
            return

        if not preview:
            self._clear_table()
            self._set_progress(0, 0)
            self.status_var.set("Pa gen okenn fichye pou òganize.")
            return

        dest_root = target / subdir if subdir else target
        confirm = messagebox.askyesno(
            "Konfimasyon",
            f"Èske ou vle deplase {len(preview)} fichye nan:\n{dest_root} ?",
        )
        if not confirm:
            return

        self._clear_table()
        self._set_progress(0, len(preview))
        self._set_buttons_enabled(False)

        def on_progress(current: int, total: int, src: Path, dst: Path) -> None:
            self._set_progress(current, total)
            if src != dst:
                self.tree.insert(
                    "", tk.END, values=(src.name, self._format_dest(target, dst), "Deplase")
                )
                self.tree.yview_moveto(1.0)
                self.status_var.set(f"Ap deplase: {src.name} -> {dst.parent.name}/")
            self.root.update_idletasks()

        try:
            actions = organize_directory(
                target_dir=target,
                categories=categories,
                dry_run=False,
                fallback_category=fallback,
                output_subdir=subdir,
                on_progress=on_progress,
            )
        finally:
            self._set_buttons_enabled(True)

        folder_counts = Counter(dst.parent for _, dst in actions)
        folders_summary = "\n".join(
            f"• {folder} ({count} fichye)"
            for folder, count in sorted(folder_counts.items(), key=lambda item: item[0].name)
        )
        self.status_var.set(f"Siksè: {len(actions)} fichye òganize nan {dest_root}")
        messagebox.showinfo(
            "Òganizasyon fini avèk siksè!",
            f"{len(actions)} fichye deplase nan:\n{dest_root}\n\nDosye kote fichye yo ye:\n{folders_summary}",
        )

    def toggle_watch(self) -> None:
        if self._watching:
            self._watching = False
            if self._watch_job is not None:
                self.root.after_cancel(self._watch_job)
                self._watch_job = None
            self.watch_btn.config(text="Kòmanse Siveye (Auto)")
            self.status_var.set("Siveyans otomatik la kanpe.")
        else:
            target = Path(self.target_var.get()).expanduser()
            if not target.exists() or not target.is_dir():
                messagebox.showerror("Erè", f"Dosye a pa egziste:\n{target}")
                return
            self._watching = True
            self.watch_btn.config(text="Kanpe Siveyans")
            self.status_var.set(f"Ap siveye otomatikman: {target}")
            self._watch_tick()

    def _watch_tick(self) -> None:
        if not self._watching:
            return

        target = Path(self.target_var.get()).expanduser()
        try:
            actions = organize_directory(
                target_dir=target,
                categories=self._selected_categories(),
                dry_run=False,
                fallback_category=self._selected_fallback(),
                output_subdir=self._selected_subdir(),
            )
            if actions:
                self._set_progress(len(actions), len(actions))
                self._populate_table(target, actions, "Auto-Deplase")
                self.status_var.set(f"Auto: {len(actions)} nouvo fichye deplase nan {target}")
        except FileNotFoundError:
            self.toggle_watch()
            return

        self._watch_job = self.root.after(5000, self._watch_tick)


def main() -> None:
    root = tk.Tk()
    FileOrganizerApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
