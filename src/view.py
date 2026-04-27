"""Window bus and tray manager — orchestrates UI lifecycle, tray icon, and monitor events."""

import os
import tkinter as tk
from tkinter import messagebox
from queue import Queue, Empty
import threading
import logging
from typing import Optional

from PIL import Image
import pystray

from src.theme import apply_theme, COLORS
from src.config_manager import ConfigManager
from src.audio import AudioManager
from src.monitor import Monitor, State
from src.questions import get_questions, get_current_period
from src.window import ReminderWindow

logger = logging.getLogger(__name__)


class View:
    """Central controller: tray icon, tkinter event loop, and monitor-to-UI bridge."""

    def __init__(self, root_dir: str, test_mode: bool = False):
        self.root_dir = root_dir
        self._test_mode = test_mode
        self._cycle_count = 0
        self.config_manager = ConfigManager(root_dir)
        if self._test_mode:
            self.config_manager.config["audio_enabled"] = False
        self.audio_manager = AudioManager(self.config_manager.config, root_dir)
        self.gui_queue: Queue = Queue()
        self.monitor = Monitor(self.config_manager, self.audio_manager, self.gui_queue,
                               test_mode=test_mode)

        self.root = tk.Tk()
        self.root.withdraw()
        apply_theme()

        def _tk_excepthook(exc_type, exc_value, exc_tb):
            import traceback
            msg = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
            logger.critical("Tkinter unhandled exception:\n%s", msg)
        self.root.report_callback_exception = _tk_excepthook

        self._reminder: Optional[ReminderWindow] = None
        self._tray_icon: Optional[pystray.Icon] = None
        self._startup_grace = True

        self._start_tray()
        self._poll_queue()
        delay_ms = 15000 if not self._test_mode else 0
        self.root.after(delay_ms, self._start_monitor)

    def _start_tray(self):
        icon_path = os.path.join(self.root_dir, "src", "assets", "icon.png")
        if not os.path.isfile(icon_path):
            image = Image.new("RGB", (64, 64), color=(35, 134, 54))
        else:
            image = Image.open(icon_path)
        menu = pystray.Menu(
            pystray.MenuItem("显示窗口", self._on_tray_show, default=True),
            pystray.MenuItem("暂停 / 继续", self._on_tray_pause_resume),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("强制休息", self._on_tray_force_break),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem("退出", self._on_tray_exit),
        )
        self._tray_icon = pystray.Icon("work_health", image, "Work Health — 久坐健康助手", menu)
        threading.Thread(target=self._tray_icon.run, daemon=True, name="Tray").start()

    def _poll_queue(self):
        """Poll the GUI queue every 100ms for events from the monitor thread."""
        try:
            while True:
                msg = self.gui_queue.get_nowait()
                self._handle_event(msg)
        except Empty:
            pass
        self.root.after(100, self._poll_queue)

    def _handle_event(self, msg: dict):
        event = msg.get("event")
        state = msg.get("state", "")
        remaining = msg.get("remaining", 0)

        try:
            if event == "timer_update":
                if self._reminder and self._reminder.is_alive():
                    self._reminder.update_timer(remaining)
                if self._tray_icon:
                    m, s = divmod(remaining, 60)
                    self._tray_icon.title = f"Work Health [{state}] {m:02d}:{s:02d}"

            elif event == "show_prompt":
                logger.info("Event: show_prompt")
                self._show_reminder(mode="prompt")

            elif event == "state_change":
                logger.info("Event: state_change state=%s remaining=%d", state, remaining)
                if self._tray_icon:
                    m, s = divmod(remaining, 60)
                    self._tray_icon.title = f"Work Health [{state}] {m:02d}:{s:02d}"

            elif event == "show_break":
                logger.info("Event: show_break remaining=%d", remaining)
                self._show_reminder(mode="break")

            elif event == "show_work":
                logger.info("Event: show_work — hiding reminder")
                self._hide_reminder()
                if self._test_mode:
                    self._cycle_count += 1
                    if self._cycle_count >= 1:
                        logger.info("Test cycle complete — shutting down in 2s")
                        self.root.after(2000, self._shutdown)
        except Exception:
            logger.exception("Unhandled error in _handle_event")


    def _show_reminder(self, mode: str):
        if self._reminder and self._reminder.is_alive():
            self._reminder.set_mode(mode)
            if mode == "prompt":
                period = get_current_period()
                questions = get_questions(3, period)
                self._reminder.set_questions(questions)
            self._reminder.show()
        else:
            life_game = self.config_manager.life_game
            self._reminder = ReminderWindow(
                life_game_data=life_game,
                on_answer=self._on_answer,
                on_dismiss=self._on_dismiss,
                on_health_save=self._on_health_save,
            )
            self._reminder.set_mode(mode)
            if mode == "prompt":
                period = get_current_period()
                questions = get_questions(3, period)
                self._reminder.set_questions(questions)
            self._reminder.show()

        if self._test_mode and mode == "prompt":
            self.root.after(1500, self._test_auto_answer)

    def _hide_reminder(self):
        if self._reminder:
            if self._reminder.is_alive():
                logger.info("Hiding and closing ReminderWindow")
                self._reminder.close()
            self._reminder = None

    def _on_answer(self, answers: list):
        period = get_current_period()
        logger.info("Saving journal entry: %d answers, period=%s", len(answers), period)
        self.config_manager.add_journal_entry(answers, period)
        self.monitor.user_ready("submit")

    def _on_dismiss(self, action: str = "dismiss"):
        logger.info("Dismiss action: %s", action)
        self.monitor.user_ready(action)

    def _on_health_save(self, data: dict):
        logger.info("Saving health data: %s", data)
        self.config_manager.add_health_entry(data)

    def _test_auto_answer(self):
        """Auto-submit test answers in test mode."""
        if self._reminder and self._reminder.is_alive():
            answers = [{
                "question_id": "test",
                "category": "测试",
                "question": "测试模式自动回答",
                "answer": "测试 — 自动提交"
            }]
            self._on_answer(answers)

    def _on_tray_show(self, icon, item):
        self._show_reminder(mode="prompt")

    def _on_tray_pause_resume(self, icon, item):
        if self.monitor._paused:
            self.monitor.resume()
        else:
            self.monitor.pause()

    def _on_tray_force_break(self, icon, item):
        self.monitor.force_break()

    def _on_tray_exit(self, icon, item):
        icon.stop()
        self._shutdown()

    def _start_monitor(self):
        self._startup_grace = False
        logger.info("Startup grace period ended — starting monitor")
        self.monitor.start()

    def _shutdown(self):
        logger.info("Shutting down...")
        self.monitor.stop()
        if self._reminder:
            self._reminder.close()
        self.root.after(100, self.root.destroy)

    def run(self):
        self.root.mainloop()
