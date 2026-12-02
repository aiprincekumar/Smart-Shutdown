# -*- coding: utf-8 -*-
"""
gui.components.settings_card_builders: Reusable Fluent Dark card builders for SettingsView.
Extracts General, Limits, and Actions card factories with typed dataclass configs (Rule 28).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
import tkinter as tk
from typing import Any, Callable, Dict, Optional, Tuple

from core.models import DEFAULT_SIMULATION_SECONDS
from gui.components.modern_checkbox import ModernCheckbox
from gui.components.modern_slider import (
    ModernSlider,
    SliderSpec,
    SliderStyle,
    format_slider_value,
)
from gui.theme import (
    ACCENT_CYAN, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_CARD, BORDER_MUTED,
    FONT_BADGE, FONT_BODY, FONT_BODY_BOLD, SLIDER_PILL_BG, SLIDER_PILL_BORDER,
    STATUS_AMBER, STATUS_EMERALD, TEXT_MUTED, TEXT_PRIMARY, TEXT_SECONDARY,
)


@dataclass(frozen=True)
class ToggleCardConfig:
    """Configuration payload for creating a boolean toggle card."""

    subtab: str
    title: str
    desc: str
    var: tk.BooleanVar
    keywords: str
    on_toggle: Optional[Callable[[], None]] = None
    wraplength: int = 0


@dataclass(frozen=True)
class SliderCardConfig:
    """Configuration payload for creating a numeric slider card."""

    subtab: str
    title: str
    var: Any
    from_: float
    to_: float
    unit: str
    desc: str
    keywords: str
    is_double: bool = False
    step: float = 1.0
    page_step: Optional[float] = None
    resolution: float = 1.0
    default_value: Optional[float] = None


@dataclass(frozen=True)
class RadioCardConfig:
    """Configuration payload for creating a multi-option radio selector card."""

    subtab: str
    title: str
    desc: str
    var: tk.StringVar
    options: Tuple[Tuple[str, str], ...]
    keywords: str


def bind_responsive_wrap(card: tk.Widget, desc_lbl: tk.Label, min_wrap: int, pad_px: int) -> None:
    """Dynamically adjust description wraplength on card resize when delta >= 8px."""
    def _on_configure(event: tk.Event) -> None:
        if getattr(event, "widget", None) is not card or int(getattr(event, "width", 0)) <= 1:
            return
        try:
            if not desc_lbl.winfo_exists():
                return
            target = max(min_wrap, int(event.width) - pad_px)
            current = int(float(desc_lbl.cget("wraplength") or 0))
            if abs(target - current) >= 8:
                desc_lbl.config(wraplength=target)
        except (tk.TclError, ValueError):
            pass

    card.bind("<Configure>", _on_configure, add="+")


def create_toggle_card(
    parent: tk.Widget,
    spec: ToggleCardConfig,
    pad: Tuple[int, int] = (10, 6),
    wraplength: int = 0,
) -> tk.Frame:
    """Construct a Fluent Dark toggle card widget from a ToggleCardConfig."""
    card = tk.Frame(parent, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=pad[0], pady=pad[1])
    row = tk.Frame(card, bg=BG_SURFACE)
    row.pack(fill="x")
    lbl = tk.Frame(row, bg=BG_SURFACE)
    lbl.pack(side="left", fill="x", expand=True)
    tk.Label(lbl, text=spec.title, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(anchor="w")
    is_two_col = pad[0] <= 10
    wrap = wraplength or spec.wraplength or (235 if is_two_col else 560)
    desc_lbl = tk.Label(
        lbl, text=spec.desc, font=FONT_BADGE, fg=TEXT_SECONDARY,
        bg=BG_SURFACE, wraplength=wrap, justify="left", anchor="w",
    )
    desc_lbl.pack(anchor="w", fill="x", pady=(2, 0))
    bind_responsive_wrap(card, desc_lbl, 180 if is_two_col else 260, 56 if is_two_col else 80)
    ModernCheckbox(row, variable=spec.var, command=spec.on_toggle, bg=BG_SURFACE).pack(side="right", padx=4)
    return card


def add_toggle_card(view: Any, spec: ToggleCardConfig) -> None:
    """Append a toggle card to view._cards under its target subtab."""
    card = create_toggle_card(view.cards_frame, spec, pad=(12, 8))
    view._cards.append((card, spec.subtab, f"{spec.title} {spec.desc} {spec.keywords}"))


def bind_slider_label(var: Any, lbl_val: tk.Label, unit: str, is_double: bool = False) -> None:
    """Keep numeric readout label synchronized whenever slider variable changes."""
    def _sync(*_args: Any) -> None:
        try:
            if lbl_val.winfo_exists():
                lbl_val.config(text=format_slider_value(var.get(), unit, is_double))
        except (tk.TclError, ValueError):
            pass

    trace_id = var.trace_add("write", _sync)

    def _cleanup(event: tk.Event) -> None:
        if event.widget is lbl_val:
            try:
                var.trace_remove("write", trace_id)
            except tk.TclError:
                pass

    lbl_val.bind("<Destroy>", _cleanup, add="+")


def add_slider_card(view: Any, spec: SliderCardConfig) -> Dict[str, Any]:
    """Create a Fluent Dark ModernSlider card, register it, and return widget handles."""
    card = tk.Frame(view.cards_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=12, pady=8)
    row_top = tk.Frame(card, bg=BG_SURFACE)
    row_top.pack(fill="x")
    title_lbl = tk.Label(row_top, text=spec.title, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE)
    title_lbl.pack(side="left")
    lbl_val = tk.Label(
        row_top, text=format_slider_value(spec.var.get(), spec.unit, spec.is_double),
        font=FONT_BADGE, fg=ACCENT_CYAN, bg=SLIDER_PILL_BG,
        highlightbackground=SLIDER_PILL_BORDER, highlightthickness=1, padx=8, pady=1,
    )
    lbl_val.pack(side="right")
    desc_lbl = tk.Label(
        card, text=spec.desc, font=FONT_BADGE, fg=TEXT_SECONDARY,
        bg=BG_SURFACE, wraplength=560, justify="left", anchor="w",
    )
    desc_lbl.pack(anchor="w", pady=(2, 4))
    bind_responsive_wrap(card, desc_lbl, 260, 80)
    slider = ModernSlider(
        card,
        SliderSpec(
            variable=spec.var, from_=spec.from_, to_=spec.to_, unit=spec.unit,
            step=spec.step, page_step=spec.page_step, resolution=spec.resolution,
            is_double=spec.is_double, default_value=spec.default_value,
        ),
        SliderStyle(bg=BG_SURFACE, show_range_labels=True),
    )
    slider.pack(fill="x", pady=(4, 0))
    bind_slider_label(spec.var, lbl_val, spec.unit, spec.is_double)
    view._cards.append((card, spec.subtab, f"{spec.title} {spec.desc} {spec.keywords}"))
    return {"card": card, "title": title_lbl, "value": lbl_val, "desc": desc_lbl, "scale": slider.scale, "slider": slider}


def add_radio_card(view: Any, spec: RadioCardConfig) -> Tuple[tk.Frame, Dict[str, tk.Radiobutton]]:
    """Create a Fluent Dark radio selector card, register it, and return (card, buttons)."""
    card = tk.Frame(view.cards_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=12, pady=8)
    tk.Label(card, text=spec.title, font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(anchor="w")
    desc_lbl = tk.Label(
        card, text=spec.desc, font=FONT_BADGE, fg=TEXT_SECONDARY,
        bg=BG_SURFACE, wraplength=560, justify="left", anchor="w",
    )
    desc_lbl.pack(anchor="w", pady=(2, 6))
    bind_responsive_wrap(card, desc_lbl, 260, 80)
    radios = tk.Frame(card, bg=BG_SURFACE)
    radios.pack(fill="x")
    buttons: Dict[str, tk.Radiobutton] = {}
    for label, val in spec.options:
        btn = tk.Radiobutton(
            radios, text=label, variable=spec.var, value=val,
            bg=BG_SURFACE, fg=TEXT_PRIMARY, selectcolor=BG_SUBSURFACE,
            activebackground=BG_SURFACE, activeforeground=ACCENT_CYAN, font=FONT_BODY, cursor="hand2",
        )
        btn.pack(side="left", padx=8)
        buttons[val] = btn
    view._cards.append((card, spec.subtab, f"{spec.title} {spec.desc} {spec.keywords}"))
    return card, buttons


def build_general_cards(view: Any) -> None:
    """Create General sub-tab toggle, AI polling, and prompt waiting mode cards."""
    specs = (
        ToggleCardConfig(
            "general", "Start Smart Shutdown automatically with Windows",
            "Creates startup shortcut to monitor and protect workstation on boot.",
            view.var_startup, "startup boot windows run autostart", view._on_startup_toggle,
        ),
        ToggleCardConfig(
            "general", "Minimize to System Tray on close [X]",
            "Dock to system tray on Close [X] instead of exiting Smart Shutdown immediately.",
            view.var_minimize_tray, "tray minimize close background notification",
        ),
        ToggleCardConfig(
            "general", "Show floating Mini HUD on startup",
            "Launches directly into the compact topmost overlay HUD on boot.",
            view.var_mini_hud_startup, "mini hud overlay floating topmost startup",
        ),
    )
    for spec in specs:
        add_toggle_card(view, spec)
    add_slider_card(view, SliderCardConfig(
        "general", "🤖 AI Re-Check Interval (minutes)", view.var_ai_recheck, 1, 30, "m",
        "How often the daemon re-evaluates AI sessions when busy.",
        "ai recheck interval minutes polling transcript", False, 1, 5, 1, 5,
    ))
    _card_wait, view._waiting_mode_radios = add_radio_card(view, RadioCardConfig(
        "general", "💬 Interactive Prompt Waiting Mode",
        "Select how Smart Shutdown handles pending ask_question / grill-me prompts.",
        view.var_waiting_mode,
        (("Unlimited", "Unlimited"), ("Timer", "Timer"), (f"Hybrid ({int(view.var_hybrid_timeout.get())}m)", "Hybrid")),
        "waiting mode prompt unlimited timer hybrid grill-me ask_question",
    ))
    view._hybrid_radio_btn = view._waiting_mode_radios.get("Hybrid")
    widgets = add_slider_card(view, SliderCardConfig(
        "general", "⏱️ Hybrid Prompt Timeout (minutes)", view.var_hybrid_timeout, 1, 60, "m",
        "Max wait duration in Hybrid or Fixed Timer waiting mode before countdown resumes.",
        "waiting hybrid timeout timer prompt minutes", False, 1, 5, 1, 10,
    ))
    widgets["note"] = tk.Label(
        widgets["card"], text="Inactive in Unlimited mode — prompt waits indefinitely",
        font=FONT_BADGE, fg=TEXT_MUTED, bg=BG_SURFACE, anchor="w", justify="left",
    )
    view._hybrid_timeout_widgets = widgets


def sync_waiting_mode_ui(view: Any) -> None:
    """Sync Hybrid ({m}m) radio text and conditional disabled state of Hybrid timeout slider."""
    try:
        mins = int(float(view.var_hybrid_timeout.get()))
    except (tk.TclError, ValueError):
        mins = 10
    hybrid_btn = getattr(view, "_hybrid_radio_btn", None) or getattr(view, "_waiting_mode_radios", {}).get("Hybrid")
    try:
        if hybrid_btn is not None and hybrid_btn.winfo_exists():
            hybrid_btn.config(text=f"Hybrid ({mins}m)")
    except tk.TclError:
        pass
    widgets = getattr(view, "_hybrid_timeout_widgets", None)
    if not widgets:
        return
    unlimited = str(view.var_waiting_mode.get()) == "Unlimited"
    try:
        scale, title, val, note = widgets["scale"], widgets["title"], widgets["value"], widgets["note"]
        slider = widgets.get("slider")
        if not (scale.winfo_exists() and title.winfo_exists() and val.winfo_exists() and note.winfo_exists()):
            return
        if slider is not None and slider.winfo_exists():
            slider.set_state("disabled" if unlimited else "normal")
        else:
            scale.config(state="disabled" if unlimited else "normal")
        title.config(fg=TEXT_MUTED if unlimited else TEXT_PRIMARY)
        val.config(
            fg=TEXT_MUTED if unlimited else ACCENT_CYAN,
            bg=BG_SUBSURFACE if unlimited else SLIDER_PILL_BG,
            highlightbackground=BORDER_MUTED if unlimited else SLIDER_PILL_BORDER,
        )
        if unlimited and note.winfo_manager() != "pack":
            note.pack(anchor="w", pady=(4, 0))
        elif not unlimited and note.winfo_manager() == "pack":
            note.pack_forget()
    except tk.TclError:
        pass


def build_limits_cards(view: Any) -> None:
    """Create Limits sub-tab cards holding solely the 5 numeric sliders."""
    specs = (
        SliderCardConfig(
            "limits", "Inactivity Timeout (minutes)", view.var_inactivity, 1, 120, "m",
            "Time without user mouse or keyboard input before countdown triggers.",
            "inactivity timeout idle input user minutes", False, 1, 10, 1, 1,
        ),
        SliderCardConfig(
            "limits", "Master Countdown Timer (minutes)", view.var_timer, 1, 60, "m",
            "Duration of grace countdown before target power action executes.",
            "master countdown timer shutdown minutes duration", False, 1, 5, 1, 15,
        ),
        SliderCardConfig(
            "limits", "Simulation Duration (seconds)", view.var_sim_timer, 10, 3600, "s",
            "Dry-run countdown duration in Simulation mode (default: 300s / 5m).",
            "simulation duration timer dry run seconds", False, 10, 60, 5, DEFAULT_SIMULATION_SECONDS,
        ),
        SliderCardConfig(
            "limits", "CPU Activity Threshold (%)", view.var_cpu, 1, 100, "%",
            "Inhibits shutdown if background CPU utilization exceeds this value.",
            "cpu processor activity threshold busy percent", True, 1.0, 10.0, 0.5, 15.0,
        ),
        SliderCardConfig(
            "limits", "Network Throughput Threshold (KB/s)", view.var_net, 0, 10000, " KB/s",
            "Inhibits shutdown if download throughput exceeds this speed.",
            "network throughput download transfer speed kb threshold", True, 50.0, 250.0, 10.0, 50.0,
        ),
    )
    for spec in specs:
        add_slider_card(view, spec)


def build_actions_cards(view: Any) -> None:
    """Create target power action, coordinator execution mode, and grace window cards."""
    add_radio_card(view, RadioCardConfig(
        "actions", "⚡ Target Power Action",
        "Select power operation dispatched when timer reaches zero.",
        view.var_target_action,
        (("Shutdown", "Shutdown"), ("Hibernate", "Hibernate"), ("Sleep", "Sleep"), ("Lock Screen", "Lock Screen")),
        "target power action shutdown hibernate sleep lock screen",
    ))

    card_mode = tk.Frame(view.cards_frame, bg=BG_SURFACE, highlightbackground=BORDER_CARD, highlightthickness=1, padx=12, pady=8)
    tk.Label(card_mode, text="🧪 Coordinator Execution Mode", font=FONT_BODY_BOLD, fg=TEXT_PRIMARY, bg=BG_SURFACE).pack(anchor="w")
    mode_desc = tk.Label(
        card_mode, text="Toggle between live system shutdown, 30s/10s demos, or 5m simulation.",
        font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SURFACE, wraplength=560, justify="left", anchor="w",
    )
    mode_desc.pack(anchor="w", pady=(2, 6))
    bind_responsive_wrap(card_mode, mode_desc, 260, 80)
    modes = tk.Frame(card_mode, bg=BG_SURFACE)
    modes.pack(fill="x")
    for m_val, m_lbl in (("Live", "⚡ Live"), ("Demo (30s)", "⚡ Demo (30s)"), ("Demo (10s)", "🧪 Demo (10s)"), ("Simulation", "🛡️ Simulation")):
        btn = tk.Button(modes, text=m_lbl, font=FONT_BADGE, relief="flat", bd=0, padx=7, pady=4, highlightthickness=1, highlightbackground=BORDER_CARD, cursor="hand2", command=lambda v=m_val: view.set_mode(v))
        btn.pack(side="left", padx=3)
        view._mode_buttons[m_val] = btn
    view._cards.append((card_mode, "actions", "mode switcher coordinator execution live demo 10s 30s simulation"))

    add_slider_card(view, SliderCardConfig(
        "actions", "🪟 Pre-Shutdown App Close Window (seconds)", view.var_pre_close, 10, 120, "s",
        "Grace period before power action to cleanly close user applications.",
        "pre shutdown close window grace seconds apps", False, 5, 15, 1, 30,
    ))


def build_empty_search_label(view: Any) -> None:
    """Create empty-state feedback label shown when search matches zero settings."""
    view.lbl_empty_search = tk.Label(
        view.cards_frame, text="No matching settings found", font=FONT_BODY, fg=TEXT_MUTED,
        bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=14, pady=24,
    )


def build_top_toolbar(view: Any) -> None:
    """Build single-row 6-subtab navigation bar and search entry fitting 720px width."""
    view.toolbar = tk.Frame(view, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=4, pady=4)
    view.toolbar.pack(fill="x", padx=4, pady=(2, 4))
    left = tk.Frame(view.toolbar, bg=BG_SURFACE)
    left.pack(side="left")
    for tid, label in view.SUBTABS:
        act = (tid == view.active_subtab)
        btn = tk.Button(
            left, text=label, font=FONT_BADGE, relief="flat", bd=0, padx=4, pady=3, cursor="hand2",
            bg="#0D2535" if act else BG_SUBSURFACE, fg=ACCENT_CYAN if act else TEXT_SECONDARY,
            highlightthickness=1, highlightbackground=ACCENT_CYAN if act else BORDER_MUTED,
            activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY,
            command=lambda t=tid: view.set_subtab(t),
        )
        btn.pack(side="left", padx=1)
        view._subtab_buttons[tid] = btn
    right = tk.Frame(view.toolbar, bg=BG_SURFACE)
    right.pack(side="right")
    view.search_var = tk.StringVar()
    view.entry_search = tk.Entry(
        right, textvariable=view.search_var, bg=BG_SUBSURFACE, fg=TEXT_PRIMARY,
        insertbackground=TEXT_PRIMARY, font=FONT_BODY, relief="flat",
        highlightthickness=1, highlightbackground=BORDER_MUTED, width=12,
    )
    view.entry_search.pack(side="left", padx=2)
    view.btn_clear_search = tk.Button(
        right, text="✕", font=FONT_BADGE, bg=BG_SUBSURFACE, fg=TEXT_SECONDARY,
        activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY,
        relief="flat", bd=0, padx=4, pady=1, cursor="hand2", command=view.clear_search,
    )
    view.entry_search.bind("<Escape>", lambda _e: view.clear_search())
    view.search_var.trace_add("write", lambda *_: view.filter_settings(view.search_var.get()))


def sync_search_clear_button(view: Any) -> None:
    """Show the compact search clear button only when search_var is non-empty."""
    btn = getattr(view, "btn_clear_search", None)
    if btn is None:
        return
    try:
        if not btn.winfo_exists():
            return
        has_text = bool(getattr(view, "search_var", None) and view.search_var.get())
        if has_text and btn.winfo_manager() != "pack":
            btn.pack(side="left", padx=(0, 2))
        elif not has_text and btn.winfo_manager() == "pack":
            btn.pack_forget()
    except tk.TclError:
        pass


def build_footer(view: Any) -> None:
    """Build Settings footer bar with Reset Defaults, status feedback, and Save Changes."""
    view.footer = tk.Frame(view, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=6, pady=4)
    view.footer.pack(fill="x", padx=4, pady=(2, 4))
    view.btn_reset = tk.Button(view.footer, text="🔄 Reset Defaults", font=FONT_BODY_BOLD, bg=BG_SUBSURFACE, fg=STATUS_AMBER, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=12, pady=4, cursor="hand2", command=view._on_reset_clicked)
    view.btn_reset.pack(side="left", padx=4)
    view.lbl_status = tk.Label(view.footer, text="", font=FONT_BADGE, fg=STATUS_EMERALD, bg=BG_SURFACE)
    view.lbl_status.pack(side="left", padx=10)
    view.btn_save = tk.Button(view.footer, text="💾 Save Changes", font=FONT_BODY_BOLD, bg="#0D2535", fg=ACCENT_CYAN, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=16, pady=4, cursor="hand2", command=view._on_save_clicked)
    view.btn_save.pack(side="right", padx=4)
