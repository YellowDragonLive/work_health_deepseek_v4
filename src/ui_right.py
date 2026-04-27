"""Right panel: Health metrics input — weight, blood pressure, heart rate, notes."""

import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
from src.theme import FONTS, COLORS


class HealthPanel(tk.Frame):
    """Panel for recording daily health metrics: weight, blood pressure, heart rate."""

    def __init__(self, parent, on_save=None, **kwargs):
        super().__init__(parent, bg=COLORS["bg_panel"], **kwargs)
        self.on_save = on_save
        self._entries = {}
        self._build()

    def _build(self):
        header = tk.Label(
            self, text="健康指标", font=FONTS["subtitle"],
            fg=COLORS["fg_primary"], bg=COLORS["bg_panel"]
        )
        header.pack(anchor="w", padx=20, pady=(15, 10))

        fields = [
            ("体重 (kg)", "weight"),
            ("收缩压 (mmHg)", "bp_sys"),
            ("舒张压 (mmHg)", "bp_dia"),
            ("心率 (bpm)", "heart_rate"),
        ]
        for label_text, key in fields:
            row = tk.Frame(self, bg=COLORS["bg_panel"])
            row.pack(fill="x", padx=20, pady=3)
            tk.Label(
                row, text=label_text, width=18, anchor="w",
                font=FONTS["small"], fg=COLORS["fg_secondary"], bg=COLORS["bg_panel"]
            ).pack(side="left")
            entry = tk.Entry(
                row, font=FONTS["small"], width=12,
                bg=COLORS["bg_input"], fg=COLORS["fg_primary"],
                insertbackground=COLORS["fg_primary"],
                relief="flat", borderwidth=0
            )
            entry.pack(side="left", ipady=3)
            self._entries[key] = entry

        tk.Label(
            self, text="备注", font=FONTS["small"],
            fg=COLORS["fg_secondary"], bg=COLORS["bg_panel"]
        ).pack(anchor="w", padx=20, pady=(10, 2))
        self._notes = tk.Text(
            self, height=4, font=FONTS["small"],
            bg=COLORS["bg_input"], fg=COLORS["fg_primary"],
            insertbackground=COLORS["fg_primary"],
            relief="flat", borderwidth=0, wrap="word"
        )
        self._notes.pack(fill="x", padx=20, pady=(0, 10))

        btn_frame = tk.Frame(self, bg=COLORS["bg_panel"])
        btn_frame.pack(fill="x", padx=20, pady=(5, 15))
        save_btn = tk.Button(
            btn_frame, text="保存记录", font=FONTS["button"], padx=15, pady=4,
            bg=COLORS["bg_button"], fg=COLORS["fg_primary"],
            activebackground=COLORS["bg_button_hover"],
            relief="flat", cursor="hand2",
            command=self._on_save
        )
        save_btn.pack(side="right")

        today_label = tk.Label(
            self, text=f"记录日期: {datetime.now().strftime('%Y-%m-%d')}",
            font=FONTS["small"], fg=COLORS["fg_muted"], bg=COLORS["bg_panel"]
        )
        today_label.pack(anchor="w", padx=20, pady=(0, 10))

    def _on_save(self):
        data = {}
        for key, entry in self._entries.items():
            val = entry.get().strip()
            if val:
                try:
                    data[key] = float(val)
                except ValueError:
                    messagebox.showwarning("输入错误", f"请输入有效的数字: {key}")
                    return
        notes = self._notes.get("1.0", "end-1c").strip()
        if notes:
            data["notes"] = notes
        if not data:
            messagebox.showinfo("提示", "请至少输入一项健康指标")
            return
        if self.on_save:
            self.on_save(data)
        for entry in self._entries.values():
            entry.delete(0, "end")
        self._notes.delete("1.0", "end")
        messagebox.showinfo("保存成功", "健康数据已记录")

    def get_data(self) -> dict:
        """Collect current form data without saving."""
        data = {}
        for key, entry in self._entries.items():
            val = entry.get().strip()
            if val:
                try:
                    data[key] = float(val)
                except ValueError:
                    continue
        notes = self._notes.get("1.0", "end-1c").strip()
        if notes:
            data["notes"] = notes
        return data

    def clear(self):
        for entry in self._entries.values():
            entry.delete(0, "end")
        self._notes.delete("1.0", "end")
