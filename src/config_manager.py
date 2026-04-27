"""Unified JSON I/O manager for all configuration and data files."""

import json
import os
import logging
from datetime import date, datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


class ConfigManager:
    """Manages all 4 JSON files: config, life_game, journal, health."""

    def __init__(self, root_dir: str):
        self.root_dir = root_dir
        self._config_path = os.path.join(root_dir, "config.json")
        self._life_game_path = os.path.join(root_dir, "life_game.json")
        self._journal_path = os.path.join(root_dir, "journal_data.json")
        self._health_path = os.path.join(root_dir, "health_data.json")
        self._config_cache: Optional[dict] = None
        self._life_game_cache: Optional[dict] = None
        self._journal_cache: Optional[dict] = None
        self._health_cache: Optional[dict] = None

    def _read_json(self, path: str, default: dict) -> dict:
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, json.JSONDecodeError) as e:
            logger.warning("Failed to read %s: %s", path, e)
            return default

    def _write_json(self, path: str, data: dict):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    @property
    def config(self) -> dict:
        """Load and cache config.json."""
        if self._config_cache is None:
            self._config_cache = self._read_json(self._config_path, {
                "version": "1.0",
                "work_duration": 25,
                "break_duration": 5,
                "long_break_duration": 15,
                "snooze_duration": 5,
                "pomodoro_long_interval": 4,
                "auto_start": False,
                "audio_enabled": True,
                "music": {"work": "", "break": "", "prompt": ""},
                "schedule": {}
            })
        return self._config_cache

    def save_config(self, data: Optional[dict] = None):
        if data:
            self._config_cache = data
        if self._config_cache:
            self._write_json(self._config_path, self._config_cache)

    def invalidate_config(self):
        self._config_cache = None

    @property
    def life_game(self) -> dict:
        if self._life_game_cache is None:
            self._life_game_cache = self._read_json(self._life_game_path, {
                "vision": "",
                "anti_vision": "",
                "purpose": "",
                "values": [],
                "goals": [],
                "mission": ""
            })
        return self._life_game_cache

    @property
    def journal(self) -> dict:
        if self._journal_cache is None:
            self._journal_cache = self._read_json(self._journal_path, {"entries": []})
        return self._journal_cache

    def add_journal_entry(self, answers: list, period: str = ""):
        entry = {
            "date": str(date.today()),
            "time": datetime.now().strftime("%H:%M:%S"),
            "period": period,
            "answers": answers
        }
        journal = self.journal
        journal.setdefault("entries", []).append(entry)
        logger.info("Journal entry added: period=%s count=%d", period, len(answers))
        self._write_json(self._journal_path, journal)

    def invalidate_journal(self):
        self._journal_cache = None

    @property
    def health(self) -> dict:
        if self._health_cache is None:
            self._health_cache = self._read_json(self._health_path, {"entries": []})
        return self._health_cache

    def add_health_entry(self, data: dict):
        entry = {
            "date": str(date.today()),
            "time": datetime.now().strftime("%H:%M:%S"),
            **data
        }
        health = self.health
        health.setdefault("entries", []).append(entry)
        logger.info("Health entry added: %s", data)
        self._write_json(self._health_path, health)

    def invalidate_health(self):
        self._health_cache = None

    def get_today_journal(self) -> list:
        today = str(date.today())
        return [e for e in self.journal.get("entries", []) if e.get("date") == today]

    def get_today_health(self) -> list:
        today = str(date.today())
        return [e for e in self.health.get("entries", []) if e.get("date") == today]
