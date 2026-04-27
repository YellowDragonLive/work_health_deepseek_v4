"""Audio manager with path self-healing, using pygame for playback."""

import os
import glob
import logging
from typing import Optional
from enum import Enum

logger = logging.getLogger(__name__)


class AudioState(Enum):
    WORK = "work"
    BREAK = "break"
    PROMPT = "prompt"


class AudioManager:
    """Handles audio loading, path self-healing, and playback per state."""

    def __init__(self, config: dict, root_dir: str):
        self._config = config
        self.root_dir = root_dir
        self._played_states: set = set()
        self._initialized = False
        self._current_state: Optional[AudioState] = None

    def _init_pygame(self):
        if self._initialized:
            return
        try:
            import pygame
            pygame.mixer.init()
            self._initialized = True
        except Exception as e:
            logger.warning("pygame init failed: %s", e)

    def _resolve_path(self, configured_path: str) -> Optional[str]:
        if not configured_path:
            return None
        abs_path = os.path.join(self.root_dir, configured_path)
        if os.path.isfile(abs_path):
            return abs_path
        filename = os.path.basename(configured_path)
        candidates = []
        for ext in [".wav", ".mp3", ".ogg"]:
            pattern = f"**/*{filename}*{ext}"
            candidates.extend(glob.glob(pattern, root_dir=self.root_dir, recursive=True))
            candidates.extend(glob.glob(os.path.join(self.root_dir, pattern), recursive=True))
        candidates = [os.path.join(self.root_dir, c).replace("/", os.sep) for c in candidates]
        candidates = list(dict.fromkeys(candidates))
        if candidates:
            healed = candidates[0]
            logger.info("Audio path healed: %s -> %s", configured_path, healed)
            return healed
        logger.warning("Audio file not found: %s", configured_path)
        return None

    def _stop_all(self):
        try:
            import pygame
            pygame.mixer.music.stop()
        except Exception:
            pass

    def play_for_state(self, state: AudioState):
        if not self._config.get("audio_enabled", True):
            return
        if state in self._played_states:
            return
        try:
            self._init_pygame()
            key_map = {
                AudioState.WORK: "work",
                AudioState.BREAK: "break",
                AudioState.PROMPT: "prompt",
            }
            key = key_map.get(state, "")
            music_config = self._config.get("music", {})
            file_path = music_config.get(key, "")
            resolved = self._resolve_path(file_path)
            if not resolved:
                return
            import pygame
            self._stop_all()
            pygame.mixer.music.load(resolved)
            pygame.mixer.music.play(loops=0)
            self._played_states.add(state)
            self._current_state = state
            logger.info("Playing audio for state: %s file=%s", state.value, resolved)
        except Exception as e:
            logger.warning("Audio playback failed for %s: %s", state.value, e)

    def reset_play_state(self):
        self._played_states.clear()
        self._current_state = None

    def stop(self):
        self._stop_all()
