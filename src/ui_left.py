"""Left panel: Life Game display — vision, anti-vision, purpose, values, goals, mission."""

import tkinter as tk
from tkinter import ttk
import textwrap
import logging
from src.theme import FONTS, COLORS

logger = logging.getLogger(__name__)


class LifeGamePanel(tk.Frame):
    """Displays the 6 core components of the Life Game framework."""

    def __init__(self, parent, life_game_data: dict, **kwargs):
        super().__init__(parent, bg=COLORS["bg_panel"], **kwargs)
        self.data = life_game_data
        self._scroll_binding_id: str = ""
        self._build()

    def _section_label(self, text: str) -> tk.Label:
        return tk.Label(
            self, text=text,
            font=FONTS["body_bold"], fg=COLORS["accent"],
            bg=COLORS["bg_panel"], anchor="w", justify="left"
        )

    def _wrapped_text(self, text: str, width: int = 30) -> str:
        if not text:
            return ""
        return "\n".join(textwrap.wrap(text, width=width))

    def _text_label(self, text: str) -> tk.Label:
        return tk.Label(
            self, text=self._wrapped_text(text),
            font=FONTS["small"], fg=COLORS["fg_secondary"],
            bg=COLORS["bg_panel"], anchor="w", justify="left"
        )

    def _build(self):
        self._teardown_scroll()
        canvas = tk.Canvas(self, bg=COLORS["bg_panel"], highlightthickness=0)
        scrollbar = ttk.Scrollbar(self, orient="vertical", command=canvas.yview)
        container = tk.Frame(canvas, bg=COLORS["bg_panel"])

        container.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=container, anchor="nw", tags="inner")
        canvas.configure(yscrollcommand=scrollbar.set)

        inner = tk.Frame(container, bg=COLORS["bg_panel"], padx=20, pady=15)
        inner.pack(fill="both", expand=True)

        header = tk.Label(
            inner, text="人生游戏", font=FONTS["subtitle"],
            fg=COLORS["fg_primary"], bg=COLORS["bg_panel"]
        )
        header.pack(anchor="w", pady=(0, 15))

        sections = [
            ("愿景 Vision", self.data.get("vision", "")),
            ("反愿景 Anti-Vision", self.data.get("anti_vision", "")),
            ("目的 Purpose", self.data.get("purpose", "")),
        ]
        for title, content in sections:
            if content:
                self._section_label(title).pack(anchor="w", pady=(10, 2))
                self._text_label(content).pack(anchor="w", pady=(0, 5))

        values = self.data.get("values", [])
        if values:
            self._section_label("价值观 Values").pack(anchor="w", pady=(10, 2))
            vals_text = "  ·  ".join(values)
            self._text_label(vals_text).pack(anchor="w", pady=(0, 5))

        goals = self.data.get("goals", [])
        if goals:
            self._section_label("目标 Goals").pack(anchor="w", pady=(10, 2))
            for g in goals:
                tk.Label(
                    inner, text=f"☐  {g}",
                    font=FONTS["small"], fg=COLORS["fg_secondary"],
                    bg=COLORS["bg_panel"], anchor="w", justify="left"
                ).pack(anchor="w", pady=(1, 1))

        mission = self.data.get("mission", "")
        if mission:
            self._section_label("使命 Mission").pack(anchor="w", pady=(10, 2))
            self._text_label(mission).pack(anchor="w", pady=(0, 15))

        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self._bind_scroll(canvas)

    def _bind_scroll(self, canvas: tk.Canvas):
        def _on_mousewheel(event):
            try:
                canvas.yview_scroll(-1 * int(event.delta / 120), "units")
            except tk.TclError:
                pass
        toplevel = self.winfo_toplevel()
        self._scroll_binding_id = toplevel.bind("<MouseWheel>", _on_mousewheel, add="+")
        canvas.bind("<MouseWheel>", _on_mousewheel, add="+")

    def _teardown_scroll(self):
        if self._scroll_binding_id:
            try:
                toplevel = self.winfo_toplevel()
                toplevel.unbind("<MouseWheel>", self._scroll_binding_id)
            except tk.TclError:
                pass
            self._scroll_binding_id = ""

    def destroy(self):
        self._teardown_scroll()
        super().destroy()

    def refresh(self, data: dict):
        """Reload with new life game data."""
        self.data = data
        for child in self.winfo_children():
            child.destroy()
        self._build()
