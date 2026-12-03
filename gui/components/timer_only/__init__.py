# -*- coding: utf-8 -*-
"""
gui.components.timer_only: Feature-sliced TimerOnlyWindow package exports.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from gui.components.timer_only.contracts import (
    MINI_BORDER_COLOR,
    MINI_GAUGE_SIZE,
    MINI_HUD_SIZE,
    TimerCountdownSnapshot,
    VALID_MODES,
    normalize_timer_only_mode,
)
from gui.components.timer_only.window import TimerOnlyWindow

__all__ = [
    "TimerOnlyWindow",
    "TimerCountdownSnapshot",
    "VALID_MODES",
    "MINI_HUD_SIZE",
    "MINI_GAUGE_SIZE",
    "MINI_BORDER_COLOR",
    "normalize_timer_only_mode",
]
