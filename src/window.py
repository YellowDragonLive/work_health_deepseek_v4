"""Full-screen reminder window with 3-panel layout: left (life game), center (timer+questions), right (health)."""

import tkinter as tk
from tkinter import ttk
import logging
from typing import Callable, Optional
from src.theme import FONTS, COLORS
from src.ui_left import LifeGamePanel
from src.ui_right import HealthPanel

logger = logging.getLogger(__name__)


class ReminderWindow:
    """Full-screen modal overlay for break, prompt, and reflection phases."""

    def __init__(
        self,
        life_game_data: dict,
        on_answer: Optional[Callable] = None,
        on_dismiss: Optional[Callable] = None,
        on_health_save: Optional[Callable] = None,
    ):
        self.root = tk.Toplevel()
        self.root.title("Work Health — 久坐健康助手")
        self.root.attributes("-fullscreen", True)
        self.root.attributes("-topmost", True)
        self.root.configure(bg=COLORS["bg_dark"])
        self.root.bind("<Escape>", lambda e: self._escape())
        self.root.protocol("WM_DELETE_WINDOW", self._escape)

        self.on_answer = on_answer
        self.on_dismiss = on_dismiss
        self.on_health_save = on_health_save
        self._life_game_data = life_game_data
        self._questions = []
        self._answer_widgets = []
        self._mode = "prompt"
        self._closing = False

        self._build_layout()
        logger.info("ReminderWindow created")

    def _build_layout(self):
        self.root.grid_columnconfigure(0, weight=1, uniform="col")
        self.root.grid_columnconfigure(1, weight=2, uniform="col")
        self.root.grid_columnconfigure(2, weight=1, uniform="col")
        self.root.grid_rowconfigure(0, weight=1)

        self._left_panel = LifeGamePanel(self.root, self._life_game_data)
        self._left_panel.grid(row=0, column=0, sticky="nsew", padx=(0, 1), pady=0)

        self._center = tk.Frame(self.root, bg=COLORS["bg_dark"])
        self._center.grid(row=0, column=1, sticky="nsew", padx=1)
        self._center.grid_columnconfigure(0, weight=1)

        self._right_panel = HealthPanel(
            self.root,
            on_save=lambda data: self._handle_health_save(data)
        )
        self._right_panel.grid(row=0, column=2, sticky="nsew", padx=(1, 0), pady=0)

        self._build_center()

    def _build_center(self):
        self._timer_label = tk.Label(
            self._center, text="00:00", font=FONTS["timer"],
            fg=COLORS["accent_green"], bg=COLORS["bg_dark"]
        )
        self._timer_label.pack(pady=(40, 10))

        self._state_label = tk.Label(
            self._center, text="", font=FONTS["subtitle"],
            fg=COLORS["fg_primary"], bg=COLORS["bg_dark"]
        )
        self._state_label.pack(pady=(0, 20))

        self._questions_frame = tk.Frame(self._center, bg=COLORS["bg_dark"])
        self._questions_frame.pack(fill="both", expand=True, padx=40)

        self._button_frame = tk.Frame(self._center, bg=COLORS["bg_dark"])
        self._button_frame.pack(pady=(10, 30))

    def _clear_questions(self):
        for widget in self._questions_frame.winfo_children():
            widget.destroy()
        self._answer_widgets.clear()

    def set_questions(self, questions: list):
        self._clear_questions()
        self._questions = questions
        if not questions:
            return
        for i, q in enumerate(questions):
            cat = q.get("category", "")
            text = q.get("question", "")
            header = f"{cat}" if cat else f"问题 {i+1}"
            lbl = tk.Label(
                self._questions_frame, text=f"{i+1}. {header}",
                font=FONTS["body_bold"], fg=COLORS["accent"],
                bg=COLORS["bg_dark"], anchor="w"
            )
            lbl.pack(fill="x", pady=(10, 2))
            q_lbl = tk.Label(
                self._questions_frame, text=text,
                font=FONTS["question"], fg=COLORS["fg_primary"],
                bg=COLORS["bg_dark"], anchor="w", justify="left", wraplength=500
            )
            q_lbl.pack(fill="x", pady=(0, 5))
            text_widget = tk.Text(
                self._questions_frame, height=3, font=FONTS["answer"],
                bg=COLORS["bg_input"], fg=COLORS["fg_primary"],
                insertbackground=COLORS["fg_primary"],
                relief="flat", borderwidth=0, wrap="word"
            )
            text_widget.pack(fill="x", pady=(0, 8))
            self._answer_widgets.append((q, text_widget))

    def set_mode(self, mode: str):
        self._mode = mode
        for widget in self._button_frame.winfo_children():
            widget.destroy()
        if mode in ("prompt", "reflection"):
            self._state_label.configure(text="深度自省")
            self._build_prompt_buttons()
        elif mode == "break":
            self._state_label.configure(text="休息一下")
            self._build_break_buttons()

    def _build_prompt_buttons(self):
        submit_btn = tk.Button(
            self._button_frame, text="提交自省", font=FONTS["button"],
            bg=COLORS["bg_button"], fg=COLORS["fg_primary"],
            activebackground=COLORS["bg_button_hover"],
            relief="flat", cursor="hand2", padx=30, pady=6,
            command=self._submit_answers
        )
        submit_btn.pack(side="left", padx=10)
        skip_btn = tk.Button(
            self._button_frame, text="跳过 → 休息", font=FONTS["button"],
            bg=COLORS["bg_button_secondary"], fg=COLORS["fg_secondary"],
            activebackground=COLORS["border"],
            relief="flat", cursor="hand2", padx=25, pady=6,
            command=self._skip_to_break
        )
        skip_btn.pack(side="left", padx=10)

    def _build_break_buttons(self):
        complete_btn = tk.Button(
            self._button_frame, text="休息结束，继续工作", font=FONTS["button"],
            bg=COLORS["bg_button"], fg=COLORS["fg_primary"],
            activebackground=COLORS["bg_button_hover"],
            relief="flat", cursor="hand2", padx=30, pady=6,
            command=self._dismiss
        )
        complete_btn.pack(side="left", padx=10)
        snooze_btn = tk.Button(
            self._button_frame, text="再休息一会儿 +5分", font=FONTS["button"],
            bg=COLORS["bg_button_secondary"], fg=COLORS["accent_orange"],
            activebackground=COLORS["border"],
            relief="flat", cursor="hand2", padx=25, pady=6,
            command=self._snooze
        )
        snooze_btn.pack(side="left", padx=10)

    def update_timer(self, seconds: int):
        if self._closing:
            return
        try:
            m, s = divmod(seconds, 60)
            self._timer_label.configure(text=f"{m:02d}:{s:02d}")
            if seconds <= 10:
                self._timer_label.configure(fg=COLORS["accent_red"])
            elif seconds <= 30:
                self._timer_label.configure(fg=COLORS["accent_orange"])
            else:
                self._timer_label.configure(fg=COLORS["accent_green"])
        except tk.TclError:
            pass

    def _collect_answers(self) -> list:
        results = []
        for q, widget in self._answer_widgets:
            text = widget.get("1.0", "end-1c").strip()
            if text:
                results.append({
                    "question_id": q.get("id", ""),
                    "category": q.get("category", ""),
                    "question": q.get("question", ""),
                    "answer": text
                })
        return results

    def _submit_answers(self):
        answers = self._collect_answers()
        if self.on_answer and answers:
            self.on_answer(answers)
        self._clear_questions()
        self._dismiss()

    def _skip_to_break(self):
        if self.on_dismiss:
            self.on_dismiss(action="skip")
        self._clear_questions()

    def _snooze(self):
        if self.on_dismiss:
            self.on_dismiss(action="snooze")

    def _handle_health_save(self, data: dict):
        if self.on_health_save:
            self.on_health_save(data)

    def _dismiss(self):
        if self.on_dismiss:
            self.on_dismiss(action="dismiss")

    def _escape(self):
        if self.on_dismiss:
            self.on_dismiss(action="escape")

    def show(self):
        if self._closing:
            return
        try:
            self.root.deiconify()
            self.root.lift()
            self.root.focus_force()
            logger.info("ReminderWindow shown (mode=%s)", self._mode)
        except tk.TclError as e:
            logger.warning("ReminderWindow show failed: %s", e)

    def hide(self):
        self.root.withdraw()

    def close(self):
        if self._closing:
            return
        self._closing = True
        logger.info("ReminderWindow closing...")
        try:
            self._left_panel.destroy()
            self._right_panel.destroy()
            self.root.destroy()
            logger.info("ReminderWindow destroyed")
        except tk.TclError as e:
            logger.warning("ReminderWindow close error: %s", e)

    def is_alive(self) -> bool:
        if self._closing:
            return False
        try:
            return self.root.winfo_exists()
        except tk.TclError:
            return False
