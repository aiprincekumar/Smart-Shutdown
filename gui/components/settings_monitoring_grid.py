# -*- coding: utf-8 -*-
"""
gui.components.settings_monitoring_grid: Modular Monitoring sub-tab 2-column grid,
bulk toolbar, Required/Optional cards, locked Core Trigger, and live search filter.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 230 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, List, Optional, Tuple

from core.monitoring_registry import (
    MONITORING_FEATURE_SPECS, MONITORING_KEYS, MonitorFeatureSpec, OPTIONAL_MONITOR_KEYS,
)
from gui.components.modern_checkbox import ModernCheckbox
from gui.components.settings_card_builders import bind_responsive_wrap
from gui.components.settings_grid_layout import reflow_responsive_grid
from gui.responsive_fonts import get_named_font
from gui.theme import (
    ACCENT_CYAN, BG_BASE, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_CARD,
    FONT_BADGE, FONT_BODY_BOLD, STATUS_AMBER, STATUS_EMERALD, TEXT_PRIMARY, TEXT_SECONDARY,
)


def build_monitoring_toolbar(view: Any) -> None:
    """Build Monitoring toolbar with active counter badge and Optional/Recommended buttons."""
    font_badge = get_named_font(view, "FONT_BADGE")
    view.monitoring_toolbar = tk.Frame(
        view.cards_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=8, pady=5,
    )
    badge = tk.Frame(view.monitoring_toolbar, bg="#0D2E24", highlightbackground=BORDER_CARD, highlightthickness=1, padx=8, pady=3)
    badge.pack(side="left")
    view._mon_toolbar_left = badge
    total = len(MONITORING_FEATURE_SPECS)
    view.lbl_monitoring_counter = tk.Label(
        badge, text=f"[{total} / {total} Monitors Active]", font=font_badge, fg=STATUS_EMERALD, bg="#0D2E24",
    )
    view.lbl_monitoring_counter.pack()
    right = tk.Frame(view.monitoring_toolbar, bg=BG_SURFACE)
    right.pack(side="right")
    view._mon_toolbar_right = right
    view._mon_toolbar_buttons = []
    actions = (
        ("☑️ Enable Optional", lambda: set_optional_monitors(view, True)),
        ("⬜ Disable Optional", lambda: set_optional_monitors(view, False)),
        ("↺ Recommended", lambda: set_recommended_monitors(view)),
    )
    for text, cmd in actions:
        btn = tk.Button(
            right, text=text, font=font_badge, bg=BG_SUBSURFACE, fg=TEXT_SECONDARY,
            activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY,
            relief="flat", bd=0, padx=7, pady=3, cursor="hand2", command=cmd,
        )
        btn.pack(side="left", padx=2)
        view._mon_toolbar_buttons.append(btn)


def build_monitoring_cards(view: Any) -> None:
    """Create Required (6) and Optional (8) monitoring sections in 2-column grids."""
    view._monitoring_sections = []
    view._monitoring_badges = {}
    _build_monitoring_section(view, "required", "🔒 Required — Core Triggers & Safety Inhibitors")
    _build_monitoring_section(view, "optional", "🧩 Optional — Observability & Hardware Telemetry")
    sync_monitoring_counters(view)


def _build_monitoring_section(view: Any, group_id: str, heading: str) -> None:
    """Build one monitoring group section header and 2-column responsive card grid."""
    sec_frame = tk.Frame(view.cards_frame, bg=BG_BASE)
    hdr = tk.Frame(sec_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=10, pady=6)
    hdr.pack(fill="x", padx=6, pady=(6, 2))
    tk.Label(hdr, text=heading, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(side="left")
    cnt_lbl = tk.Label(hdr, text="(0/0)", font=FONT_BADGE, fg=STATUS_EMERALD, bg="#0D2E24", padx=6, pady=2)
    cnt_lbl.pack(side="right")
    grid_frame = tk.Frame(sec_frame, bg=BG_BASE)
    grid_frame.pack(fill="x", padx=2, pady=(3, 0))
    grid_frame.columnconfigure(0, weight=1, uniform="mon_col")
    grid_frame.columnconfigure(1, weight=1, uniform="mon_col")
    specs = [s for s in MONITORING_FEATURE_SPECS if s.group == group_id]
    entries = [_create_monitor_card(view, grid_frame, spec) for spec in specs]
    view._monitoring_sections.append((group_id, sec_frame, grid_frame, cnt_lbl, entries))


def _apply_locked_checkbox(cb: ModernCheckbox) -> None:
    """Keep locked Core Trigger checkbox permanently checked and non-interactive."""
    cb.set(True)
    cb.configure(cursor="arrow")
    cb.bind("<Button-1>", lambda _e: "break")
    cb.bind("<Enter>", lambda _e: "break")
    cb.bind("<Leave>", lambda _e: "break")


def _create_monitor_card(
    view: Any, grid_frame: tk.Frame, spec: MonitorFeatureSpec,
) -> Tuple[tk.Frame, MonitorFeatureSpec, Optional[tk.Label], ModernCheckbox]:
    """Construct a single monitoring feature card with status badge and ModernCheckbox."""
    card = tk.Frame(grid_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=10, pady=7)
    top = tk.Frame(card, bg=BG_SURFACE)
    top.pack(fill="x")
    tk.Label(top, text=spec.label, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(side="left")
    badge_lbl: Optional[tk.Label] = None
    if spec.group == "required":
        bg_pill = "#0D2E24" if spec.locked else "#261C14"
        fg_pill = STATUS_EMERALD if spec.locked else STATUS_AMBER
        badge_lbl = tk.Label(top, text=f"[{spec.badge}]", font=FONT_BADGE, fg=fg_pill, bg=bg_pill, padx=5, pady=1)
        badge_lbl.pack(side="left", padx=(6, 0))
        view._monitoring_badges[spec.key] = badge_lbl
    var = view.var_monitoring[spec.key]
    cb = ModernCheckbox(
        top, variable=var,
        command=(None if spec.locked else lambda k=spec.key: _on_monitor_toggled(view, k)),
        bg=BG_SURFACE,
    )
    cb.pack(side="right", padx=(6, 2))
    if spec.locked:
        _apply_locked_checkbox(cb)
    desc_lbl = tk.Label(
        card, text=spec.description, font=FONT_BADGE, fg=TEXT_SECONDARY,
        bg=BG_SURFACE, wraplength=235, justify="left", anchor="w",
    )
    desc_lbl.pack(anchor="w", pady=(3, 0))
    bind_responsive_wrap(card, desc_lbl, 180, 56)
    return (card, spec, badge_lbl, cb)


def _on_monitor_toggled(view: Any, key: str) -> None:
    """Handle single monitor checkbox toggle and enforce inactivity lock."""
    if key == "inactivity":
        view.var_monitoring["inactivity"].set(True)
    sync_monitoring_counters(view)


def set_optional_monitors(view: Any, enabled: bool) -> None:
    """Enable or disable all 8 Optional monitors without altering Required monitors."""
    for key in OPTIONAL_MONITOR_KEYS:
        if key in view.var_monitoring:
            view.var_monitoring[key].set(bool(enabled))
    sync_monitoring_counters(view)


def set_recommended_monitors(view: Any) -> None:
    """Restore all 14 canonical monitors to recommended active state."""
    for key in MONITORING_KEYS:
        if key in view.var_monitoring:
            view.var_monitoring[key].set(True)
    sync_monitoring_counters(view)


def _sync_card_visuals(view: Any, entry: Tuple[tk.Frame, MonitorFeatureSpec, Optional[tk.Label], ModernCheckbox]) -> bool:
    """Sync locked invariant, warning inhibitor badge, and card border for one monitor card."""
    card, spec, badge_lbl, cb = entry
    var = view.var_monitoring[spec.key]
    if spec.locked:
        if not var.get():
            var.set(True)
        if not cb.get():
            cb.set(True)
        return True
    active = bool(var.get())
    if badge_lbl is not None and spec.group == "required":
        if active:
            badge_lbl.config(text="[⚠️ Safety Inhibitor]", fg=STATUS_AMBER, bg="#261C14")
            card.config(highlightbackground=BORDER_CARD)
        else:
            badge_lbl.config(text="[⚠️ Inhibitor Off]", fg=STATUS_AMBER, bg="#2D2210")
            card.config(highlightbackground=STATUS_AMBER)
    return active


def sync_monitoring_counters(view: Any) -> None:
    """Synchronize master active counter, group counts, and Safety Inhibitor badges."""
    if not hasattr(view, "_monitoring_sections"):
        return
    active_total = 0
    total_all = len(MONITORING_FEATURE_SPECS)
    for group_id, _sec, _grid, cnt_lbl, entries in view._monitoring_sections:
        checked = sum(1 for e in entries if _sync_card_visuals(view, e))
        active_total += checked
        total = len(entries)
        if checked == total:
            fg, bg = STATUS_EMERALD, "#0D2E24"
        elif group_id == "required":
            fg, bg = STATUS_AMBER, "#2D2210"
        elif checked > 0:
            fg, bg = ACCENT_CYAN, "#0D2535"
        else:
            fg, bg = TEXT_SECONDARY, BG_SUBSURFACE
        cnt_lbl.config(text=f"({checked}/{total})", fg=fg, bg=bg)
    if hasattr(view, "lbl_monitoring_counter"):
        view.lbl_monitoring_counter.config(text=f"[{active_total} / {total_all} Monitors Active]")


def _reflow_monitoring_section(section: Tuple[Any, ...], query: str, show_mon: bool, cols: int = 2) -> int:
    """Filter cards in one monitoring section and grid-reflow visible items."""
    _gid, sec_frame, grid_frame, _cnt, entries = section
    visible: List[tk.Frame] = []
    for card, spec, _badge, _cb in entries:
        haystack = f"{spec.label} {spec.description} {spec.keywords} {spec.group} {spec.badge}".lower()
        if not query or query in haystack:
            visible.append(card)
        else:
            card.grid_forget()
    if not (show_mon and visible):
        sec_frame.pack_forget()
        return 0
    sec_frame.pack(fill="x", padx=4, pady=(2, 6))
    reflow_responsive_grid(grid_frame, visible, cols, "mon_col", pad=(4, 3))
    return len(visible)


def _first_visible_monitoring_section(sections: Any, counts: List[int]) -> Optional[tk.Frame]:
    """Return the first monitoring section frame that has at least one visible card."""
    for sec, cnt in zip(sections, counts):
        if cnt > 0:
            return sec[1]
    return None


def refresh_monitoring_visibility(view: Any, query: str) -> int:
    """Show/hide Monitoring toolbar, sections, and cards for active subtab or search."""
    sections = getattr(view, "_monitoring_sections", None)
    if not sections:
        return 0
    toolbar = getattr(view, "monitoring_toolbar", None)
    if toolbar is not None:
        toolbar.pack_forget()
    show_mon = (view.active_subtab == "monitoring") or bool(query)
    cols = max(1, int(getattr(view, "responsive_grid_cols", 2)))
    counts = [_reflow_monitoring_section(sec, query, show_mon, cols) for sec in sections]
    should_pack = any(counts) if query else (view.active_subtab == "monitoring")
    if toolbar is not None and should_pack:
        first_sec = _first_visible_monitoring_section(sections, counts)
        toolbar.pack(fill="x", padx=4, pady=(2, 4), before=first_sec)
    return sum(counts)
