# -*- coding: utf-8 -*-
"""
gui.components.settings_features_grid: Modular Power & Features sub-tab 2-column grid,
bulk toolbar, categorized feature cards, and live search filter.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 220 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, List, Optional, Tuple

from core.feature_registry import (
    DEFAULT_FEATURES_ENABLED,
    FEATURE_KEYS,
    FEATURE_SPECS,
    FeatureSpec,
)
from gui.components.modern_checkbox import ModernCheckbox
from gui.components.settings_card_builders import bind_responsive_wrap
from gui.components.settings_grid_layout import reflow_responsive_grid
from gui.responsive_fonts import get_named_font
from gui.theme import (
    ACCENT_CYAN, BG_BASE, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_CARD,
    FONT_BADGE, FONT_BODY_BOLD, STATUS_AMBER, STATUS_EMERALD, TEXT_PRIMARY, TEXT_SECONDARY,
)

FEATURE_CATEGORIES: Tuple[Tuple[str, str], ...] = (
    ("power", "⏻ Power Actions — System Power & Lock"),
    ("display", "🖥 Display & Wake — Monitor DPMS & Keep Awake"),
    ("timer", "⏱ Timers & Enforcement — Reset & Snooze"),
    ("window", "🪟 Windows & HUD — Dedicated Overlays"),
)


def build_features_toolbar(view: Any) -> None:
    """Build Power & Features toolbar with active counter badge and bulk action buttons."""
    font_badge = get_named_font(view, "FONT_BADGE")
    view.features_toolbar = tk.Frame(
        view.cards_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=8, pady=5,
    )
    badge = tk.Frame(
        view.features_toolbar, bg="#0D2E24", highlightbackground=BORDER_CARD, highlightthickness=1, padx=8, pady=3,
    )
    badge.pack(side="left")
    view._feat_toolbar_left = badge
    total = len(FEATURE_SPECS)
    view.lbl_features_counter = tk.Label(
        badge, text=f"[{total} / {total} Features Enabled]", font=font_badge, fg=STATUS_EMERALD, bg="#0D2E24",
    )
    view.lbl_features_counter.pack()
    right = tk.Frame(view.features_toolbar, bg=BG_SURFACE)
    right.pack(side="right")
    view._feat_toolbar_right = right
    view._feat_toolbar_buttons = []
    actions = (
        ("☑️ Enable All", lambda: set_all_features(view, True)),
        ("⬜ Disable All", lambda: set_all_features(view, False)),
        ("↺ Reset Defaults", lambda: reset_default_features(view)),
    )
    for text, cmd in actions:
        btn = tk.Button(
            right, text=text, font=font_badge, bg=BG_SUBSURFACE, fg=TEXT_SECONDARY,
            activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY,
            relief="flat", bd=0, padx=7, pady=3, cursor="hand2", command=cmd,
        )
        btn.pack(side="left", padx=2)
        view._feat_toolbar_buttons.append(btn)


def build_features_cards(view: Any) -> None:
    """Create categorized Power & Features sections in 2-column responsive grids."""
    view._features_sections = []
    view._features_badges = {}
    for cat_id, heading in FEATURE_CATEGORIES:
        _build_features_section(view, cat_id, heading)
    sync_features_counters(view)


def _build_features_section(view: Any, cat_id: str, heading: str) -> None:
    """Build one feature category section header and 2-column responsive card grid."""
    sec_frame = tk.Frame(view.cards_frame, bg=BG_BASE)
    hdr = tk.Frame(sec_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=10, pady=6)
    hdr.pack(fill="x", padx=6, pady=(6, 2))
    tk.Label(hdr, text=heading, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(side="left")
    cnt_lbl = tk.Label(hdr, text="(0/0)", font=FONT_BADGE, fg=STATUS_EMERALD, bg="#0D2E24", padx=6, pady=2)
    cnt_lbl.pack(side="right")
    grid_frame = tk.Frame(sec_frame, bg=BG_BASE)
    grid_frame.pack(fill="x", padx=2, pady=(3, 0))
    grid_frame.columnconfigure(0, weight=1, uniform="feat_col")
    grid_frame.columnconfigure(1, weight=1, uniform="feat_col")
    specs = [s for s in FEATURE_SPECS if s.category == cat_id]
    entries = [_create_feature_card(view, grid_frame, spec) for spec in specs]
    view._features_sections.append((cat_id, sec_frame, grid_frame, cnt_lbl, entries))


def _create_feature_card(
    view: Any, grid_frame: tk.Frame, spec: FeatureSpec,
) -> Tuple[tk.Frame, FeatureSpec, tk.Label, ModernCheckbox]:
    """Construct a single feature toggle card with status badge and ModernCheckbox."""
    card = tk.Frame(grid_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=10, pady=7)
    top = tk.Frame(card, bg=BG_SURFACE)
    top.pack(fill="x")
    tk.Label(top, text=f"{spec.icon} {spec.label}", font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(side="left")
    badge_lbl = tk.Label(top, text="[Enabled]", font=FONT_BADGE, fg=STATUS_EMERALD, bg="#0D2E24", padx=5, pady=1)
    badge_lbl.pack(side="left", padx=(6, 0))
    view._features_badges[spec.key] = badge_lbl
    var = view.var_features[spec.key]
    cb = ModernCheckbox(
        top, variable=var,
        command=lambda _k=spec.key: sync_features_counters(view),
        bg=BG_SURFACE,
    )
    cb.pack(side="right", padx=(6, 2))
    desc_lbl = tk.Label(
        card, text=spec.description, font=FONT_BADGE, fg=TEXT_SECONDARY,
        bg=BG_SURFACE, wraplength=235, justify="left", anchor="w",
    )
    desc_lbl.pack(anchor="w", pady=(3, 0))
    bind_responsive_wrap(card, desc_lbl, 180, 56)
    return (card, spec, badge_lbl, cb)


def set_all_features(view: Any, enabled: bool) -> None:
    """Enable or disable all 9 Power & Features toggles."""
    for key in FEATURE_KEYS:
        if key in view.var_features:
            view.var_features[key].set(bool(enabled))
    sync_features_counters(view)


def reset_default_features(view: Any) -> None:
    """Restore all 9 Power & Features toggles to DEFAULT_FEATURES_ENABLED."""
    for key in FEATURE_KEYS:
        if key in view.var_features:
            view.var_features[key].set(bool(DEFAULT_FEATURES_ENABLED.get(key, True)))
    sync_features_counters(view)


def _sync_feature_card_visuals(
    view: Any, entry: Tuple[tk.Frame, FeatureSpec, tk.Label, ModernCheckbox],
) -> bool:
    """Synchronize badge and border styling for a single feature card."""
    card, spec, badge_lbl, _cb = entry
    active = bool(view.var_features[spec.key].get())
    if active:
        badge_lbl.config(text="[Enabled]", fg=STATUS_EMERALD, bg="#0D2E24")
        card.config(highlightbackground=BORDER_CARD)
    else:
        badge_lbl.config(text="[Disabled]", fg=STATUS_AMBER, bg="#2D2210")
        card.config(highlightbackground=STATUS_AMBER)
    return active


def sync_features_counters(view: Any) -> None:
    """Synchronize master enabled-features counter, category counts, and card badges."""
    if not hasattr(view, "_features_sections"):
        return
    active_total = 0
    total_all = len(FEATURE_SPECS)
    for _cat_id, _sec, _grid, cnt_lbl, entries in view._features_sections:
        checked = sum(1 for e in entries if _sync_feature_card_visuals(view, e))
        active_total += checked
        total = len(entries)
        if checked == total and total > 0:
            fg, bg = STATUS_EMERALD, "#0D2E24"
        elif checked > 0:
            fg, bg = ACCENT_CYAN, "#0D2535"
        else:
            fg, bg = TEXT_SECONDARY, BG_SUBSURFACE
        cnt_lbl.config(text=f"({checked}/{total})", fg=fg, bg=bg)
    if hasattr(view, "lbl_features_counter"):
        view.lbl_features_counter.config(text=f"[{active_total} / {total_all} Features Enabled]")


def _reflow_features_section(section: Tuple[Any, ...], query: str, show_feat: bool, cols: int = 2) -> int:
    """Filter cards in one feature category section and grid-reflow visible items."""
    _cid, sec_frame, grid_frame, _cnt, entries = section
    visible: List[tk.Frame] = []
    for card, spec, _badge, _cb in entries:
        kw_str = " ".join(spec.keywords)
        haystack = f"{spec.label} {spec.description} {kw_str} {spec.category} {spec.key}".lower()
        if not query or query in haystack:
            visible.append(card)
        else:
            card.grid_forget()
    if not (show_feat and visible):
        sec_frame.pack_forget()
        return 0
    sec_frame.pack(fill="x", padx=4, pady=(2, 6))
    reflow_responsive_grid(grid_frame, visible, cols, "feat_col", pad=(4, 3))
    return len(visible)


def _first_visible_features_section(sections: Any, counts: List[int]) -> Optional[tk.Frame]:
    """Return the first feature section frame that has at least one visible card."""
    for sec, cnt in zip(sections, counts):
        if cnt > 0:
            return sec[1]
    return None


def refresh_features_visibility(view: Any, query: str) -> int:
    """Show/hide Power & Features toolbar, sections, and cards for active subtab or search."""
    sections = getattr(view, "_features_sections", None)
    if not sections:
        return 0
    toolbar = getattr(view, "features_toolbar", None)
    if toolbar is not None:
        toolbar.pack_forget()
    show_feat = (view.active_subtab == "features") or bool(query)
    cols = max(1, int(getattr(view, "responsive_grid_cols", 2)))
    counts = [_reflow_features_section(sec, query, show_feat, cols) for sec in sections]
    should_pack = any(counts) if query else (view.active_subtab == "features")
    if toolbar is not None and should_pack:
        first_sec = _first_visible_features_section(sections, counts)
        toolbar.pack(fill="x", padx=4, pady=(2, 4), before=first_sec)
    return sum(counts)
