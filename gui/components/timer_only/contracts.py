# -*- coding: utf-8 -*-
"""
gui.components.timer_only.contracts: Immutable contracts, geometry helpers,
and exclusive mode constants for the dedicated TimerOnlyWindow.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
from typing import Optional, Tuple

from gui.theme import ACCENT_CYAN

VALID_MODES: Tuple[str, str] = ("fullscreen", "mini")
MINI_HUD_SIZE: int = 156
MINI_GAUGE_SIZE: int = MINI_HUD_SIZE - 8
MINI_BORDER_COLOR: str = ACCENT_CYAN


@dataclass(frozen=True)
class TimerCountdownSnapshot:
    """Immutable countdown and user inactivity snapshot for TimerOnlyWindow."""

    remaining_sec: int = 900
    total_sec: int = 900
    is_paused: bool = False
    idle_sec: Optional[float] = None
    idle_threshold: Optional[float] = None
    state_name: Optional[str] = None
    has_user_input: Optional[bool] = None


def normalize_timer_only_mode(mode: object) -> str:
    """Enforce exclusive two-mode invariant ('fullscreen' or 'mini')."""
    if isinstance(mode, str):
        cleaned = mode.strip().lower()
        if cleaned in VALID_MODES:
            return cleaned
    return "fullscreen"


def compute_fullscreen_gauge_size(sw: int, sh: int) -> int:
    """Compute proportional Full-Screen gauge canvas size bounded to 320..620px."""
    return max(320, min(620, int(min(sw, sh) * 0.62)))


def compute_mini_origin(sw: int, sh: int) -> Tuple[int, int]:
    """Compute top-right default (x, y) origin for Mini Timer HUD Only."""
    x = max(0, sw - MINI_HUD_SIZE - 16)
    y = min(24, max(0, sh - MINI_HUD_SIZE))
    return x, y


def clamp_mini_position(nx: int, ny: int, sw: int, sh: int) -> Tuple[int, int]:
    """Clamp dragged Mini Timer HUD Only coordinates strictly within screen bounds."""
    max_x = max(0, sw - MINI_HUD_SIZE)
    max_y = max(0, sh - MINI_HUD_SIZE)
    return max(0, min(int(nx), max_x)), max(0, min(int(ny), max_y))


__all__ = [
    "VALID_MODES",
    "MINI_HUD_SIZE",
    "MINI_GAUGE_SIZE",
    "MINI_BORDER_COLOR",
    "TimerCountdownSnapshot",
    "normalize_timer_only_mode",
    "compute_fullscreen_gauge_size",
    "compute_mini_origin",
    "clamp_mini_position",
]
