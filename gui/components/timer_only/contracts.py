# -*- coding: utf-8 -*-
"""
gui.components.timer_only.contracts: Immutable contracts, geometry helpers,
and exclusive mode constants for the dedicated TimerOnlyWindow.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
from typing import Any, Callable, Optional, Tuple

from gui.theme import ACCENT_CYAN, TRANSPARENT_KEY_COLOR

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


@dataclass(frozen=True)
class TimerOnlyViewCallbacks:
    """Action callbacks passed to Full-Screen and Mini HUD mode builders."""

    on_switch_mode: Callable[[], None]
    on_hide: Callable[[], None]
    on_toggle_transparent: Callable[[], None]


@dataclass(frozen=True)
class TimerOnlyViewHandle:
    """Built mode view handles including in-place transparency updater."""

    container: Any
    gauge: Any
    apply_transparency: Callable[[bool], None]
    btn_transparent: Optional[Any] = None
    context_menu: Optional[Any] = None


def format_transparent_toggle_label(enabled: bool) -> str:
    """Format Full-Screen background toggle pill label for current state."""
    return "◼ Solid BG" if enabled else "◐ Transparent BG"


def apply_window_transparent_color(
    window: Any,
    enabled: bool,
    key_color: str = TRANSPARENT_KEY_COLOR,
) -> bool:
    """Apply or clear the Windows -transparentcolor chroma-key attribute safely."""
    try:
        window.attributes("-transparentcolor", key_color if enabled else "")
        return True
    except Exception:
        return False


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
    "TimerOnlyViewCallbacks",
    "TimerOnlyViewHandle",
    "format_transparent_toggle_label",
    "apply_window_transparent_color",
    "normalize_timer_only_mode",
    "compute_fullscreen_gauge_size",
    "compute_mini_origin",
    "clamp_mini_position",
]
