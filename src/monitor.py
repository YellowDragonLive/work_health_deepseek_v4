"""Monitor state machine — background thread managing WORK/PROMPT/BREAK states."""

import threading
import time
import logging
from queue import Queue
from datetime import datetime
from enum import Enum
from typing import Optional
from src.audio import AudioManager, AudioState

logger = logging.getLogger(__name__)


class State(Enum):
    WORK = "WORK"
    PROMPT = "PROMPT"
    BREAK = "BREAK"


class Monitor:
    """Background state machine that drives the work-break cycle."""

    def __init__(self, config_manager, audio_manager: AudioManager, gui_queue: Queue,
                 test_mode: bool = False):
        self.config_manager = config_manager
        self.audio = audio_manager
        self.gui_queue = gui_queue
        self._test_mode = test_mode
        self.state = State.WORK
        self.remaining = 0
        self._running = False
        self._paused = False
        self._thread: Optional[threading.Thread] = None
        self._user_ready = threading.Event()
        self._user_action: Optional[str] = None
        self.pomodoro_count = 0
        self._work_duration = 25 * 60
        self._break_duration = 5 * 60

    def start(self):
        if self._running:
            return
        self._running = True
        self._paused = False
        self._user_ready.clear()
        self._reload_config()
        self.state = State.WORK
        self.remaining = self._work_duration
        self.pomodoro_count = 0
        self.audio.reset_play_state()
        self._thread = threading.Thread(target=self._run, daemon=True, name="Monitor")
        self._thread.start()
        logger.info("Monitor started (state=%s)", self.state.value)

    def stop(self):
        self._running = False
        self._user_ready.set()
        self.audio.stop()
        logger.info("Monitor stopped")

    def pause(self):
        self._paused = True
        self.audio.stop()
        logger.info("Monitor paused")

    def resume(self):
        self._paused = False
        logger.info("Monitor resumed")

    def user_ready(self, action: str = "dismiss"):
        """Called from GUI thread when user completes interaction."""
        self._user_action = action
        self._user_ready.set()

    def _reload_config(self):
        if self._test_mode:
            self._work_duration = 6
            self._break_duration = 5
            return
        cfg = self.config_manager.config
        schedule = cfg.get("schedule", {})
        now = datetime.now().time()
        try:
            morning_end_str = schedule.get("morning_rush_end", "10:30")
            morning_end = datetime.strptime(morning_end_str, "%H:%M").time()
            morning_start_str = schedule.get("morning_start", "08:00")
            morning_start = datetime.strptime(morning_start_str, "%H:%M").time()
            if morning_start <= now <= morning_end and schedule.get("morning_rush_work"):
                self._work_duration = schedule["morning_rush_work"] * 60
                self._break_duration = schedule.get("morning_rush_break", 5) * 60
            else:
                self._work_duration = cfg.get("work_duration", 25) * 60
                self._break_duration = cfg.get("break_duration", 5) * 60
        except (ValueError, TypeError):
            self._work_duration = cfg.get("work_duration", 25) * 60
            self._break_duration = cfg.get("break_duration", 5) * 60

    def _push_timer(self):
        try:
            self.gui_queue.put({
                "event": "timer_update",
                "state": self.state.value,
                "remaining": self.remaining
            })
        except Exception:
            pass

    def _push_show(self, event_name: str):
        try:
            self.gui_queue.put({
                "event": event_name,
                "state": self.state.value,
                "remaining": self.remaining
            })
        except Exception:
            pass

    def _run(self):
        self._push_show("state_change")
        while self._running:
            try:
                if self._paused:
                    time.sleep(0.5)
                    continue

                if self.state == State.PROMPT:
                    if self._user_ready.is_set():
                        self._on_user_done()
                        continue
                    time.sleep(0.5)
                    continue

                if self._user_ready.is_set():
                    self._on_user_done()
                    self._user_ready.clear()
                    continue

                time.sleep(1)
                if self._paused:
                    continue
                self.remaining -= 1
                self._push_timer()

                if self.remaining <= 0:
                    self._handle_expiry()
            except Exception as e:
                logger.exception("Monitor _run error: %s", e)
                time.sleep(0.5)

    def _handle_expiry(self):
        if self.state == State.WORK:
            logger.info("Work expired → transitioning to PROMPT")
            self.state = State.PROMPT
            self.remaining = 0
            self.audio.reset_play_state()
            self.audio.play_for_state(AudioState.PROMPT)
            self._user_ready.clear()
            self._push_show("show_prompt")
        elif self.state == State.BREAK:
            logger.info("Break expired → transitioning to WORK")
            self.state = State.WORK
            self._reload_config()
            self.remaining = self._work_duration
            self.audio.reset_play_state()
            self.audio.play_for_state(AudioState.WORK)
            self._push_show("show_work")

    def _on_user_done(self):
        action = self._user_action or "dismiss"
        self._user_ready.clear()
        logger.info("User done: action=%s current_state=%s", action, self.state.value)

        if action == "escape":
            logger.info("ESC: returning to WORK")
            self.state = State.WORK
            self._reload_config()
            self.remaining = self._work_duration
            self.audio.reset_play_state()
            self.audio.play_for_state(AudioState.WORK)
            self._push_show("show_work")
            return

        if self.state == State.PROMPT:
            if action == "snooze":
                logger.info("PROMPT snooze → WORK")
                self.state = State.WORK
                self._reload_config()
                snooze = self._get_snooze_duration()
                self.remaining = snooze
                self._push_show("show_work")
                return
            logger.info("PROMPT → BREAK (action=%s)", action)
            self.state = State.BREAK
            self.pomodoro_count += 1
            self._break_duration = self._get_break_duration()
            self.remaining = self._break_duration
            self.audio.reset_play_state()
            self.audio.play_for_state(AudioState.BREAK)
            self._push_show("show_break")

        elif self.state == State.BREAK:
            if action == "snooze":
                snooze = self._get_snooze_duration()
                self.remaining += snooze
                logger.info("BREAK snoozed: +%ds remaining=%d", snooze, self.remaining)
                self._push_timer()
                return
            logger.info("BREAK ended early → WORK")
            self.state = State.WORK
            self._reload_config()
            self.remaining = self._work_duration
            self.audio.reset_play_state()
            self.audio.play_for_state(AudioState.WORK)
            self._push_show("show_work")

    def _get_snooze_duration(self) -> int:
        if self._test_mode:
            return 1
        return self.config_manager.config.get("snooze_duration", 5) * 60

    def _get_break_duration(self) -> int:
        if self._test_mode:
            return 5
        interval = self.config_manager.config.get("pomodoro_long_interval", 4)
        if self.pomodoro_count >= interval:
            self.pomodoro_count = 0
            return self.config_manager.config.get("long_break_duration", 15) * 60
        return self.config_manager.config.get("break_duration", 5) * 60

    def update_config(self):
        self._reload_config()

    def force_break(self):
        self.state = State.WORK
        self.remaining = 0

