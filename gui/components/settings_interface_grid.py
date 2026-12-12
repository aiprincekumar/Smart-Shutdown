# -*- coding: utf-8 -*-
"""
gui.components.settings_interface_grid: Settings 'Interface' sub-tab builder.
Provides an 8-action Dashboard Dynamic Button selector with live preview badge.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Dict

from core.dashboard_actions import (
    DASHBOARD_ACTION_SPECS,
    DashboardActionSpec,
    get_dashboard_action_spec,
    normalize_dashboard_action,
)
from gui.components.settings_card_builders import (
    ToggleCardConfig,
    bind_responsive_wrap,
    create_toggle_card,
)
from gui.components.settings_grid_layout import configure_responsive_columns, reflow_responsive_grid
from gui.responsive import ResponsiveMetrics
from gui.theme import (
    ACCENT_CYAN, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_CARD, BORDER_MUTED,
    FONT_BADGE, FONT_BODY, FONT_BODY_BOLD, STATUS_EMERALD, TEXT_PRIMARY, TEXT_SECONDARY,
)


def _style_pill(pill: tk.Frame, selected: bool) -> None:
    bg = "#0D2535" if selected else BG_SUBSURFACE
    fg = ACCENT_CYAN if selected else TEXT_PRIMARY
    pill.config(bg=bg, highlightbackground=ACCENT_CYAN if selected else BORDER_MUTED)
    for child in pill.winfo_children():
        if isinstance(child, (tk.Label, tk.Radiobutton)):
            child.config(bg=bg, fg=fg)


def _sync_interface_preview(view: Any) -> None:
    """Update the live preview badge and pill highlights for the selected action."""
    var = getattr(view, "var_dashboard_action", None)
    if var is None:
        return
    key = normalize_dashboard_action(var.get())
    spec = get_dashboard_action_spec(key)
    badge = getattr(view, "_iface_preview_badge", None)
    desc_lbl = getattr(view, "_iface_preview_desc", None)
    if badge is not None and badge.winfo_exists():
        badge.config(text=f" {spec.button_text} ")
    if desc_lbl is not None and desc_lbl.winfo_exists():
        desc_lbl.config(text=spec.description)
    pills: Dict[str, tk.Frame] = getattr(view, "_iface_action_pills", {})
    for action_key, pill in pills.items():
        if pill.winfo_exists():
            _style_pill(pill, action_key == key)


def _create_action_pill(parent: tk.Widget, view: Any, spec: DashboardActionSpec) -> tk.Frame:
    """Create a clickable radio pill card for a single DashboardActionSpec."""
    pill = tk.Frame(parent, bg=BG_SUBSURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=10, pady=8, cursor="hand2")
    radio = tk.Radiobutton(
        pill, text=f"{spec.icon}  {spec.label}", variable=view.var_dashboard_action, value=spec.key,
        font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SUBSURFACE, selectcolor="#0D2535",
        activebackground=BG_HOVER, activeforeground=ACCENT_CYAN, relief="flat", bd=0, highlightthickness=0, cursor="hand2", anchor="w",
    )
    radio.pack(anchor="w", fill="x")
    desc = tk.Label(pill, text=spec.description, font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SUBSURFACE, wraplength=260, justify="left", anchor="w")
    desc.pack(anchor="w", fill="x", pady=(2, 0))
    bind_responsive_wrap(pill, desc, 180, 28)
    pill.bind("<Button-1>", lambda _e, k=spec.key: view.var_dashboard_action.set(k))
    desc.bind("<Button-1>", lambda _e, k=spec.key: view.var_dashboard_action.set(k))
    return pill


def _build_header_and_preview(card: tk.Frame, view: Any) -> None:
    header = tk.Frame(card, bg=BG_SURFACE)
    header.pack(fill="x", pady=(0, 8))
    title_box = tk.Frame(header, bg=BG_SURFACE)
    title_box.pack(side="left", fill="x", expand=True)
    tk.Label(title_box, text="Dashboard Quick-Action Button", font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(anchor="w")
    sub_lbl = tk.Label(title_box, text="Choose what the customizable 3rd pill button on the Dashboard executes when clicked.", font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SURFACE, wraplength=440, justify="left", anchor="w")
    sub_lbl.pack(anchor="w", fill="x", pady=(2, 0))
    bind_responsive_wrap(card, sub_lbl, 240, 220)
    preview_box = tk.Frame(header, bg="#0D2535", highlightbackground=ACCENT_CYAN, highlightthickness=1, padx=10, pady=6)
    preview_box.pack(side="right", padx=(10, 0))
    tk.Label(preview_box, text="LIVE PREVIEW", font=FONT_BADGE, fg=STATUS_EMERALD, bg="#0D2535").pack(anchor="e")
    view._iface_preview_badge = tk.Label(preview_box, text="", font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg="#0D2535")
    view._iface_preview_badge.pack(anchor="e", pady=(2, 0))
    view._iface_preview_desc = tk.Label(card, text="", font=FONT_BODY, fg=TEXT_SECONDARY, bg=BG_SURFACE, anchor="w", justify="left")
    view._iface_preview_desc.pack(fill="x", pady=(0, 8))


def _build_timer_only_transparency_card(view: Any) -> None:
    """Build separate Settings > Interface toggles for TimerOnlyWindow transparency."""
    card = tk.Frame(view.cards_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=12, pady=10)
    tk.Label(card, text="🪟 Timer Only Window Appearance", font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(anchor="w")
    desc_lbl = tk.Label(
        card,
        text="Use a transparent backdrop around the countdown gauge and floating controls (off by default).",
        font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SURFACE, wraplength=560, justify="left", anchor="w",
    )
    desc_lbl.pack(anchor="w", fill="x", pady=(2, 8))
    bind_responsive_wrap(card, desc_lbl, 260, 80)

    grid = tk.Frame(card, bg=BG_SURFACE)
    grid.pack(fill="x")
    grid.grid_columnconfigure(0, weight=1, uniform="iface_col")
    grid.grid_columnconfigure(1, weight=1, uniform="iface_col")
    view._iface_transparency_grid = grid

    specs = (
        ("fullscreen", "Full-Screen Transparent BG", "Float only the centered countdown circle and top/bottom control pills over your screen.", view.var_timer_only_fs_transparent, (0, 4)),
        ("mini", "Mini Timer HUD Transparent BG", "Float only the compact 148px circular dial on screen; interior stays clickable & draggable.", view.var_timer_only_mini_transparent, (4, 0)),
    )
    view._iface_transparency_toggles = {}
    for col, (key, title, desc, var, padx) in enumerate(specs):
        toggle = create_toggle_card(
            grid,
            ToggleCardConfig("interface", title, desc, var, f"transparent {key} timer only"),
            pad=(10, 8),
        )
        toggle.grid(row=0, column=col, padx=padx, pady=2, sticky="nsew")
        view._iface_transparency_toggles[key] = toggle

    view._iface_transparency_card = card
    view._cards.append((
        card,
        "interface",
        "Timer Only Window Appearance transparent background fullscreen mini hud overlay chroma solid glass",
    ))


def build_interface_cards(view: Any) -> None:
    """Build the Settings 'Interface' sub-tab with 8-action selector and live preview."""
    card = tk.Frame(view.cards_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=12, pady=10)
    _build_header_and_preview(card, view)
    grid = tk.Frame(card, bg=BG_SURFACE)
    grid.pack(fill="x")
    grid.grid_columnconfigure(0, weight=1, uniform="iface_col")
    grid.grid_columnconfigure(1, weight=1, uniform="iface_col")
    view._iface_pills_grid = grid
    view._iface_action_pills = {}
    all_keywords = ["interface", "dashboard", "button", "quick action", "custom"]
    for idx, spec in enumerate(DASHBOARD_ACTION_SPECS):
        pill = _create_action_pill(grid, view, spec)
        row, col = divmod(idx, 2)
        pill.grid(row=row, column=col, padx=4, pady=4, sticky="nsew")
        view._iface_action_pills[spec.key] = pill
        all_keywords.extend((spec.label, *spec.keywords))
    view.var_dashboard_action.trace_add("write", lambda *_: _sync_interface_preview(view))
    _sync_interface_preview(view)
    view._cards.append((card, "interface", f"Dashboard Quick-Action Button {' '.join(all_keywords)}"))
    _build_timer_only_transparency_card(view)


def apply_responsive_grid_cols(view: Any, metrics: ResponsiveMetrics) -> None:
    """Reflow action pills (1/2/4 cols) and transparency toggles (1/2 cols)."""
    pills_grid = getattr(view, "_iface_pills_grid", None)
    pills = getattr(view, "_iface_action_pills", None)
    if pills_grid is not None and pills:
        pill_cols = 1 if metrics.width < 660 else (4 if metrics.tier == "wide" else 2)
        ordered = [pills[s.key] for s in DASHBOARD_ACTION_SPECS if s.key in pills]
        reflow_responsive_grid(pills_grid, ordered, pill_cols, "iface_col", pad=(4, 4))

    trans_grid = getattr(view, "_iface_transparency_grid", None)
    toggles = getattr(view, "_iface_transparency_toggles", None)
    if trans_grid is not None and toggles:
        trans_cols = 1 if metrics.width < 660 else 2
        configure_responsive_columns(trans_grid, trans_cols, "iface_col")
        ordered_t = [toggles[k] for k in ("fullscreen", "mini") if k in toggles]
        for idx, toggle in enumerate(ordered_t):
            toggle.grid_forget()
            pad_x = 0 if trans_cols == 1 else ((0, 4) if idx == 0 else (4, 0))
            toggle.grid(row=idx // trans_cols, column=idx % trans_cols, padx=pad_x, pady=2, sticky="nsew")
