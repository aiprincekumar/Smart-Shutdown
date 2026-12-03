# -*- coding: utf-8 -*-
"""
gui.components.timer_only_window: Compatibility facade for TimerOnlyWindow.
Re-exports modular Timer Only components from gui.components.timer_only.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from gui.components.timer_only import (
    MINI_BORDER_COLOR,
    MINI_GAUGE_SIZE,
    MINI_HUD_SIZE,
    TimerCountdownSnapshot,
    TimerOnlyWindow,
    VALID_MODES,
    normalize_timer_only_mode,
)

__all__ = [
    "TimerOnlyWindow",
    "TimerCountdownSnapshot",
    "VALID_MODES",
    "MINI_HUD_SIZE",
    "MINI_GAUGE_SIZE",
    "MINI_BORDER_COLOR",
    "normalize_timer_only_mode",
]
