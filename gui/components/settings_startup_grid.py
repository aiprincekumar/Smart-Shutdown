# -*- coding: utf-8 -*-
"""
gui.components.settings_startup_grid: Consolidated Startup sub-tab 3-group layout,
conditional Mini HUD Style & Silent Startup state sync, search filter, and OS toggle.
Department 05 Frontend & Desktop Engineering Compliant (Rule 28 < 320 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import tkinter as tk
from typing import Any, Dict, List, Tuple

from core.app_closer import is_running_under_test
from core.config import STARTUP_HUD_STYLES, STARTUP_LAUNCH_MODES, save_settings_config
from core.history import get_runtime_history_store, record_startup_event
from core.startup import StartupShortcutOptions, disable_startup, enable_startup
from gui.components.settings_card_builders import (
    RadioCardConfig, ToggleCardConfig, bind_responsive_wrap, create_toggle_card,
)
from gui.components.settings_grid_layout import configure_responsive_columns, reflow_responsive_grid
from gui.theme import (
    ACCENT_CYAN, BG_BASE, BG_SUBSURFACE, BG_SURFACE, BORDER_CARD,
    FONT_BADGE, FONT_BODY, FONT_BODY_BOLD, STATUS_AMBER, STATUS_EMERALD,
    TEXT_MUTED, TEXT_PRIMARY, TEXT_SECONDARY,
)

_MODE_BADGES: Dict[str, str] = {"tray": "[System Tray]", "mini_hud": "[Mini HUD]", "window": "[Full Cockpit]"}
_STYLE_BADGES: Dict[str, str] = {"compact": "Compact", "circle_mini": "Mini Dial"}


def _normalize_hud_style(raw: Any) -> str:
    """Normalize raw Mini HUD style value against supported STARTUP_HUD_STYLES."""
    val = str(raw or "circle_mini")
    return val if val in STARTUP_HUD_STYLES else "circle_mini"


def _build_group_section(view: Any, group_id: str, heading: str, badge_text: str) -> Tuple[tk.Frame, tk.Frame]:
    """Create a Fluent Dark grouped section container with header and status badge."""
    sec_frame = tk.Frame(view.cards_frame, bg=BG_BASE)
    hdr = tk.Frame(sec_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=10, pady=6)
    hdr.pack(fill="x", padx=6, pady=(6, 2))
    tk.Label(hdr, text=heading, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(side="left")
    badge = tk.Label(hdr, text=badge_text, font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SUBSURFACE, padx=6, pady=2)
    badge.pack(side="right")
    view._startup_badges[group_id] = badge
    body = tk.Frame(sec_frame, bg=BG_BASE)
    body.pack(fill="x", padx=2, pady=(2, 0))
    sec_frame._startup_body = body
    return sec_frame, body


def _create_startup_radio_card(parent: tk.Widget, spec: RadioCardConfig) -> Dict[str, Any]:
    """Construct a Fluent Dark radio selector card and return widget handles."""
    card = tk.Frame(parent, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=12, pady=8)
    title_lbl = tk.Label(card, text=spec.title, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE)
    title_lbl.pack(anchor="w")
    desc_lbl = tk.Label(card, text=spec.desc, font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SURFACE, wraplength=560, justify="left", anchor="w")
    desc_lbl.pack(anchor="w", pady=(2, 6))
    bind_responsive_wrap(card, desc_lbl, 260, 80)
    radios = tk.Frame(card, bg=BG_SURFACE)
    radios.pack(fill="x")
    buttons: Dict[str, tk.Radiobutton] = {}
    for label, val in spec.options:
        btn = tk.Radiobutton(
            radios, text=label, variable=spec.var, value=val, bg=BG_SURFACE, fg=TEXT_PRIMARY,
            selectcolor=BG_SUBSURFACE, disabledforeground=TEXT_MUTED, activebackground=BG_SURFACE,
            activeforeground=ACCENT_CYAN, font=FONT_BODY, cursor="hand2",
            **({"command": spec.on_change} if spec.on_change is not None else {}),
        )
        btn.pack(side="left", padx=6)
        buttons[val] = btn
    return {"card": card, "title": title_lbl, "desc": desc_lbl, "radios": buttons}


def _build_boot_section(view: Any) -> None:
    """Build Group 1: Windows Boot & Auto-Startup section."""
    sec_frame, body = _build_group_section(view, "boot", "🔄 Windows Boot & Auto-Startup", "Disabled")
    spec = ToggleCardConfig(
        "startup", "Start Smart Shutdown automatically with Windows",
        "Creates Startup\\Smart_Shutdown.lnk to launch per Startup Mode.",
        view.var_startup, "startup boot windows run autostart lnk shortcut", view._on_startup_toggle,
    )
    card = create_toggle_card(body, spec, pad=(12, 8))
    view._startup_sections.append(("boot", sec_frame, [(card, f"{spec.title} {spec.desc} {spec.keywords} windows boot auto startup")]))


def _build_launch_section(view: Any) -> None:
    """Build Group 2: Startup Launch Mode & conditional Mini HUD Style section."""
    sec_frame, body = _build_group_section(view, "launch", "📥 Startup Launch Mode & HUD Style", "[System Tray]")
    mode_spec = RadioCardConfig(
        "startup", "Startup Launch Mode", "Choose what Smart Shutdown displays when launched or started with Windows.",
        view.var_startup_launch_mode, (("System Tray Minimized (Default)", "tray"), ("Mini HUD", "mini_hud"), ("Full Cockpit", "window")),
        "startup launch mode system tray minimized mini hud full cockpit window",
    )
    style_spec = RadioCardConfig(
        "startup", "Mini HUD Style",
        "Choose how Mini HUD appears when launched at startup or toggled from the tray/title bar.",
        view.var_startup_hud_style, (("Compact", "compact"), ("Mini Dial", "circle_mini")),
        "mini hud style compact bar mini dial overlay",
        on_change=lambda: handle_hud_style_change(view),
    )
    mode_w, style_w = _create_startup_radio_card(body, mode_spec), _create_startup_radio_card(body, style_spec)
    view._startup_hud_style_widgets = style_w
    view._startup_sections.append(("launch", sec_frame, [
        (mode_w["card"], f"{mode_spec.title} {mode_spec.desc} {mode_spec.keywords}"),
        (style_w["card"], f"{style_spec.title} {style_spec.desc} {style_spec.keywords}"),
    ]))


def _build_silent_section(view: Any) -> None:
    """Build Group 3: Startup Notifications & Silent Startup toggle section."""
    sec_frame, body = _build_group_section(view, "silent", "🔕 Startup Notifications", "[Notify: ON]")
    spec = ToggleCardConfig(
        "startup", "Silent Startup (No Notification)",
        "Suppress tray balloons and toast alerts when starting minimized in tray.",
        view.var_silent_startup, "silent startup notification balloon toast tray quiet",
    )
    card = create_toggle_card(body, spec, pad=(12, 8))
    note = tk.Label(card, text="Applies when starting minimized in System Tray", font=FONT_BADGE, fg=TEXT_MUTED, bg=BG_SURFACE, anchor="w", justify="left")
    view._startup_silent_widgets = {"card": card, "note": note}
    view._startup_sections.append(("silent", sec_frame, [(card, f"{spec.title} {spec.desc} {spec.keywords} notifications")]))


def build_startup_cards(view: Any) -> None:
    """Construct all 3 grouped Startup sections inside SettingsView."""
    view._startup_sections, view._startup_badges, view._syncing_startup = [], {}, False
    _build_boot_section(view)
    _build_launch_section(view)
    _build_silent_section(view)
    sync_startup_ui_state(view)


def _sync_legacy_startup_booleans(view: Any, mode: str) -> None:
    """Keep legacy start_minimized_to_tray and mini_hud_on_startup vars synced."""
    if getattr(view, "_syncing_startup", False):
        return
    view._syncing_startup = True
    try:
        if hasattr(view, "var_start_minimized_tray") and bool(view.var_start_minimized_tray.get()) != (mode == "tray"):
            view.var_start_minimized_tray.set(mode == "tray")
        if hasattr(view, "var_mini_hud_startup") and bool(view.var_mini_hud_startup.get()) != (mode == "mini_hud"):
            view.var_mini_hud_startup.set(mode == "mini_hud")
    finally:
        view._syncing_startup = False


def _sync_startup_badges(view: Any, mode: str) -> None:
    """Refresh Group 1-3 header status pills safely."""
    badges = getattr(view, "_startup_badges", {})
    boot_lbl, launch_lbl, silent_lbl = badges.get("boot"), badges.get("launch"), badges.get("silent")
    if boot_lbl is not None and boot_lbl.winfo_exists():
        on = bool(view.var_startup.get())
        boot_lbl.config(text="Enabled" if on else "Disabled", fg=STATUS_EMERALD if on else TEXT_SECONDARY, bg="#0D2E24" if on else BG_SUBSURFACE)
    if launch_lbl is not None and launch_lbl.winfo_exists():
        raw_style = view.var_startup_hud_style.get() if hasattr(view, "var_startup_hud_style") else "circle_mini"
        style = _normalize_hud_style(raw_style)
        launch_lbl.config(
            text=f"{_MODE_BADGES.get(mode, '[System Tray]')} · {_STYLE_BADGES.get(style, 'Compact')}",
            fg=ACCENT_CYAN, bg="#0D2535",
        )
    if silent_lbl is not None and silent_lbl.winfo_exists():
        if mode != "tray":
            silent_lbl.config(text="[Inactive]", fg=TEXT_MUTED, bg=BG_SUBSURFACE)
        else:
            sil = bool(view.var_silent_startup.get())
            silent_lbl.config(text="[Silent: ON]" if sil else "[Notify: ON]", fg=STATUS_EMERALD if sil else ACCENT_CYAN, bg="#0D2E24" if sil else "#0D2535")


def _set_note_visible(note: Any, visible: bool) -> None:
    """Pack or unpack a muted helper note label safely."""
    if note is None or not note.winfo_exists():
        return
    if visible and note.winfo_manager() != "pack":
        note.pack(anchor="w", pady=(4, 0))
    elif not visible and note.winfo_manager() == "pack":
        note.pack_forget()


def _sync_hud_style_controls(view: Any, mode: str) -> None:
    """Keep Mini HUD Style controls enabled across all launch modes and sync silent note."""
    widgets = getattr(view, "_startup_hud_style_widgets", None)
    if widgets:
        title = widgets.get("title")
        if title is not None and title.winfo_exists():
            title.config(fg=TEXT_PRIMARY)
        for btn in (widgets.get("radios") or {}).values():
            if btn.winfo_exists():
                btn.config(state="normal", fg=TEXT_PRIMARY)
        _set_note_visible(widgets.get("note"), False)
    silent_w = getattr(view, "_startup_silent_widgets", None)
    _set_note_visible(silent_w.get("note") if silent_w else None, mode != "tray")


def sync_startup_ui_state(view: Any) -> None:
    """Synchronize Startup badges, conditional HUD Style controls, and legacy booleans."""
    raw_mode = str(view.var_startup_launch_mode.get() or "tray") if hasattr(view, "var_startup_launch_mode") else "tray"
    mode = raw_mode if raw_mode in STARTUP_LAUNCH_MODES else "tray"
    _sync_legacy_startup_booleans(view, mode)
    try:
        _sync_startup_badges(view, mode); _sync_hud_style_controls(view, mode)
    except tk.TclError:
        pass


def refresh_startup_visibility(view: Any, query: str) -> int:
    """Show or hide Startup group sections and cards for active subtab or search."""
    sections = getattr(view, "_startup_sections", None)
    if not sections:
        return 0
    is_wide = getattr(view, "_responsive_tier", "studio") == "wide"
    show_startup, matched = (view.active_subtab == "startup") or bool(query), 0
    for gid, sec_frame, cards in sections:
        vis_cards = [c for c, kw in cards if not query or query in kw.lower()]
        for c, _kw in cards:
            c.pack_forget()
            c.grid_forget()
        if not (show_startup and vis_cards):
            sec_frame.pack_forget()
            continue
        sec_frame.pack(fill="x", padx=4, pady=(2, 6))
        body = getattr(sec_frame, "_startup_body", None)
        if is_wide and gid == "launch" and len(vis_cards) > 1 and body is not None:
            reflow_responsive_grid(body, vis_cards, 2, "startup_launch_col", pad=(4, 3))
        else:
            if body is not None:
                configure_responsive_columns(body, 1, "")
                body.grid_columnconfigure(0, weight=0, uniform="")
            for card in vis_cards:
                card.pack(fill="x", padx=4, pady=3)
        matched += len(vis_cards)
    return matched


def _persist_startup_toggle_state(view: Any, start_win: bool, opts: StartupShortcutOptions) -> None:
    """Persist startup toggle config, update saved snapshot, and emit history event."""
    mini_hud = (opts.launch_mode == "mini_hud")
    if getattr(view, "config", None) is not None:
        view.config.start_with_windows, view.config.startup_launch_mode = start_win, opts.launch_mode
        view.config.startup_hud_style, view.config.silent_startup = opts.hud_style, opts.silent
        view.config.clamp(); save_settings_config(view.config)
    if hasattr(view, "_saved_mini_hud_startup"): view._saved_mini_hud_startup = mini_hud
    if hasattr(view, "_saved_startup_presentation"): view._saved_startup_presentation = (opts.launch_mode, opts.hud_style, opts.silent)
    store = getattr(view, "history_store", None) or get_runtime_history_store()
    on_ev = getattr(view, "on_history_event", None)
    emit = (lambda _t, r: on_ev(r)) if callable(on_ev) else None
    record_startup_event(
        store, start_win, mini_hud, source="gui", countdown=opts.countdown, idle_buffer=opts.idle_buffer,
        launch_mode=opts.launch_mode, hud_style=opts.hud_style, silent_startup=opts.silent, emit_fn=emit, checkpoint=True,
    )
    if hasattr(view, "set_footer_status"):
        view.set_footer_status("✓ Windows Startup enabled" if start_win else "✓ Windows Startup disabled", STATUS_EMERALD if start_win else STATUS_AMBER)


def _read_startup_presentation(view: Any) -> Tuple[str, str, bool]:
    """Read normalized (launch_mode, hud_style, silent) tuple from SettingsView."""
    raw_mode = str(view.var_startup_launch_mode.get() or "tray") if hasattr(view, "var_startup_launch_mode") else "tray"
    raw_style = view.var_startup_hud_style.get() if hasattr(view, "var_startup_hud_style") else "circle_mini"
    silent = bool(view.var_silent_startup.get()) if hasattr(view, "var_silent_startup") else False
    return (raw_mode if raw_mode in STARTUP_LAUNCH_MODES else "tray"), _normalize_hud_style(raw_style), silent


def _resolve_startup_options(view: Any) -> StartupShortcutOptions:
    """Build StartupShortcutOptions from current SettingsView variables."""
    launch_mode, hud_style, silent = _read_startup_presentation(view)
    return StartupShortcutOptions(
        countdown=int(view.var_timer.get() * 60), idle_buffer=int(view.var_inactivity.get() * 60),
        launch_mode=launch_mode, hud_style=hud_style, silent=silent,
    )


def _persist_hud_style_selection(view: Any, style: str) -> None:
    """Sync view config snapshot and persist Mini HUD style outside test mode."""
    cfg = getattr(view, "config", None)
    if cfg is not None:
        cfg.startup_hud_style = style
        cfg.clamp()
    launch_mode, _cur_style, silent = _read_startup_presentation(view)
    if hasattr(view, "_saved_startup_presentation"):
        view._saved_startup_presentation = (launch_mode, style, silent)
    if is_running_under_test():
        return
    if cfg is not None:
        save_settings_config(cfg)
    var_startup = getattr(view, "var_startup", None)
    if var_startup is not None and bool(var_startup.get()):
        enable_startup(_resolve_startup_options(view))


def handle_hud_style_change(view: Any) -> str:
    """Apply Mini HUD Style click: sync badges, persist config, and notify live HUD."""
    has_var = hasattr(view, "var_startup_hud_style")
    raw = str(view.var_startup_hud_style.get() or "circle_mini") if has_var else "circle_mini"
    style = _normalize_hud_style(raw)
    if has_var and raw != style:
        view.var_startup_hud_style.set(style)
    sync_startup_ui_state(view)
    _persist_hud_style_selection(view, style)
    if hasattr(view, "set_footer_status"):
        view.set_footer_status(f"✓ Mini HUD style: {_STYLE_BADGES.get(style, style)}", STATUS_EMERALD)
    cb = getattr(view, "on_hud_style_change", None)
    if callable(cb):
        cb(style)
    return style


def handle_startup_toggle(view: Any) -> None:
    """Apply Windows Startup toggle safely with atomic rollback on OS failure."""
    sync_startup_ui_state(view)
    if is_running_under_test():
        return
    start_win = bool(view.var_startup.get())
    opts = _resolve_startup_options(view)
    ok = enable_startup(opts) if start_win else disable_startup()
    if not ok:
        if hasattr(view.var_startup, "set"): view.var_startup.set(not start_win)
        sync_startup_ui_state(view)
        if hasattr(view, "set_footer_status"): view.set_footer_status("⚠ Failed to update Windows Startup shortcut", "#EF4444")
        return
    _persist_startup_toggle_state(view, start_win, opts)
