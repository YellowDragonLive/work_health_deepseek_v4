"""UI tokens and styling constants for Work Health."""

import tkinter as tk

FONTS = {
    "title": ("Microsoft YaHei", 28, "bold"),
    "subtitle": ("Microsoft YaHei", 16, "bold"),
    "body": ("Microsoft YaHei", 12),
    "body_bold": ("Microsoft YaHei", 12, "bold"),
    "small": ("Microsoft YaHei", 10),
    "timer": ("Consolas", 64, "bold"),
    "question": ("Microsoft YaHei", 14),
    "answer": ("Microsoft YaHei", 12),
    "button": ("Microsoft YaHei", 12, "bold"),
    "label": ("Microsoft YaHei", 11),
}

COLORS = {
    "bg_dark": "#0D1117",
    "bg_panel": "#161B22",
    "bg_card": "#1C2333",
    "bg_input": "#0D1117",
    "bg_button": "#238636",
    "bg_button_hover": "#2EA043",
    "bg_button_secondary": "#21262D",
    "bg_button_danger": "#DA3633",
    "bg_button_danger_hover": "#F85149",
    "fg_primary": "#E6EDF3",
    "fg_secondary": "#8B949E",
    "fg_muted": "#484F58",
    "accent": "#58A6FF",
    "accent_green": "#3FB950",
    "accent_orange": "#D29922",
    "accent_red": "#F85149",
    "accent_purple": "#A371F7",
    "border": "#30363D",
    "border_active": "#58A6FF",
    "timeline_bg": "#21262D",
    "timeline_fill": "#3FB950",
}

def apply_theme():
    """Apply global ttk and tk theme defaults."""
    style = tk.ttk.Style()
    style.theme_use("clam")
    style.configure("TFrame", background=COLORS["bg_dark"])
    style.configure("TLabel", background=COLORS["bg_dark"], foreground=COLORS["fg_primary"], font=FONTS["body"])
    style.configure("TButton", font=FONTS["button"], padding=(20, 8))
    style.configure("TEntry", fieldbackground=COLORS["bg_input"], foreground=COLORS["fg_primary"], insertcolor=COLORS["fg_primary"])
    style.configure("TCheckbutton", background=COLORS["bg_panel"], foreground=COLORS["fg_primary"])
    style.configure("TNotebook", background=COLORS["bg_dark"], borderwidth=0)
    style.configure("TNotebook.Tab", background=COLORS["bg_panel"], foreground=COLORS["fg_primary"], padding=(15, 8), font=FONTS["body_bold"])
    style.map("TNotebook.Tab",
              background=[("selected", COLORS["bg_card"])],
              foreground=[("selected", COLORS["accent"])])
