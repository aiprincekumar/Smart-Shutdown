# -*- coding: utf-8 -*-
"""
gui.components.history_view: Tab 4 Lifetime Event History & Audit Timeline View.
Hosts single-row 6-subtab toolbar, search, local-midnight date filter, 3 KPI chips,
SlimScrollableFrame (5px) with PAGE_SIZE pagination, guarded Clear, and CSV export.
Department 04/05 Compliant (Level 3D <= 230 lines).
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import time
import tkinter as tk
from tkinter import filedialog, messagebox
from typing import Any, Callable, Dict, List, Optional, Sequence

from core.history.models import normalize_history_record
from gui.components.history_cards import render_empty_state, render_history_card, render_load_more_row
from gui.components.history_presenter import (
    DATE_FILTER_OPTIONS, PAGE_SIZE, SUBTAB_DEFS, build_history_csv, build_history_input,
    compute_history_kpis, matches_history_filter, slice_history_page, write_history_csv_file,
)
from gui.components.slim_scrollbar import SlimScrollableFrame
from gui.theme import (
    ACCENT_CYAN, BG_BASE, BG_HOVER, BG_SUBSURFACE, BG_SURFACE, BORDER_MUTED,
    FONT_BADGE, FONT_BODY, FONT_BODY_BOLD, STATUS_AMBER, STATUS_EMERALD, TEXT_PRIMARY, TEXT_SECONDARY,
)


class HistoryView(tk.Frame):
    """Tab 4 History View: 6 subtabs ('All' default), KPIs, paginated cards, CSV export."""

    SUBTABS = list(SUBTAB_DEFS)

    def __init__(self, parent: tk.Widget, history_store: Optional[Any] = None, on_clear: Optional[Callable[[], None]] = None, **kwargs: Any) -> None:
        page_size = kwargs.pop("page_size", PAGE_SIZE)
        confirm_clear = kwargs.pop("confirm_clear", False)
        super().__init__(parent, bg=BG_BASE, **kwargs)
        self.history_store, self.on_clear = history_store, on_clear
        self.page_size, self.confirm_clear = max(1, int(page_size)), bool(confirm_clear)
        self._visible_limit, self.active_subtab, self.date_filter, self.search_query = self.page_size, "all", "All Dates", ""
        self._events: List[Dict[str, Any]] = []
        self._event_ids: set = set()
        self._subtab_buttons: Dict[str, tk.Button] = {}
        self.btn_load_more: Optional[tk.Button] = None
        self._build_ui()
        if self.history_store is not None:
            self.load_events(self.history_store.get_events())
        else:
            self.update_kpi_display()
            self._render_cards()

    def _build_ui(self) -> None:
        self._build_toolbar()
        self._build_kpi_row()
        self._build_scroll_viewport()
        self._build_action_bar()

    def _build_toolbar(self) -> None:
        """Construct compact single-row 6-subtab toolbar fitting 720px breakpoint."""
        self.toolbar = tk.Frame(self, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=5, pady=4)
        self.toolbar.pack(fill="x", padx=4, pady=(2, 4))
        left = tk.Frame(self.toolbar, bg=BG_SURFACE)
        left.pack(side="left")
        for tid, label in SUBTAB_DEFS:
            act = (tid == self.active_subtab)
            btn = tk.Button(
                left, text=label, font=FONT_BADGE, bg="#0D2535" if act else BG_SUBSURFACE,
                fg=ACCENT_CYAN if act else TEXT_SECONDARY, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY,
                relief="flat", bd=0, padx=5, pady=3, cursor="hand2", command=lambda t=tid: self.set_subtab(t),
            )
            btn.pack(side="left", padx=1)
            self._subtab_buttons[tid] = btn
        right = tk.Frame(self.toolbar, bg=BG_SURFACE)
        right.pack(side="right")
        tk.Label(right, text="🔍", font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SURFACE).pack(side="left", padx=2)
        self.search_var = tk.StringVar()
        self.entry_search = tk.Entry(right, textvariable=self.search_var, bg=BG_SUBSURFACE, fg=TEXT_PRIMARY, insertbackground=TEXT_PRIMARY, font=FONT_BODY, relief="flat", highlightthickness=1, highlightbackground=BORDER_MUTED, width=12)
        self.entry_search.pack(side="left", padx=(0, 4))
        self.search_var.trace_add("write", lambda *_: self.filter_history(self.search_var.get()))
        self.date_var = tk.StringVar(value="All Dates")
        self.opt_date = tk.OptionMenu(right, self.date_var, *DATE_FILTER_OPTIONS, command=self._on_date_changed)
        self.opt_date.config(bg=BG_SUBSURFACE, fg=TEXT_SECONDARY, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, font=FONT_BADGE, highlightthickness=1, highlightbackground=BORDER_MUTED, bd=0, padx=4, pady=2, relief="flat", cursor="hand2")
        self.opt_date["menu"].config(bg=BG_SURFACE, fg=TEXT_PRIMARY, activebackground=BG_HOVER, activeforeground=ACCENT_CYAN)
        self.opt_date.pack(side="left")

    def _build_kpi_row(self) -> None:
        self.kpi_row = tk.Frame(self, bg=BG_BASE)
        self.kpi_row.pack(fill="x", padx=4, pady=(2, 4))
        for col in range(3):
            self.kpi_row.columnconfigure(col, weight=1)
        self.lbl_kpi_reboots = self._create_kpi_chip(self.kpi_row, 0, "Total Reboots: 0", STATUS_AMBER)
        self.lbl_kpi_pauses = self._create_kpi_chip(self.kpi_row, 1, "User Pauses: 0", ACCENT_CYAN)
        self.lbl_kpi_shutdowns = self._create_kpi_chip(self.kpi_row, 2, "Clean Shutdowns: 0", STATUS_EMERALD)

    def _create_kpi_chip(self, parent: tk.Widget, col: int, title: str, color: str) -> tk.Label:
        card = tk.Frame(parent, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=8, pady=4)
        card.grid(row=0, column=col, padx=3, sticky="ew")
        lbl = tk.Label(card, text=title, font=FONT_BADGE, fg=color, bg=BG_SURFACE)
        lbl.pack(anchor="center")
        return lbl

    def _build_scroll_viewport(self) -> None:
        """Create 5px SlimScrollableFrame viewport and preserve backward-compatible aliases."""
        self.history_viewport = SlimScrollableFrame(self, bg=BG_BASE, canvas_height=280)
        self.history_viewport.pack(fill="both", expand=True, padx=4, pady=2)
        self.canvas, self.scrollbar, self.cards_frame = self.history_viewport.canvas, self.history_viewport.scrollbar, self.history_viewport.inner_frame

    def _build_action_bar(self) -> None:
        self.action_bar = tk.Frame(self, bg=BG_SURFACE, highlightbackground=BORDER_MUTED, highlightthickness=1, padx=6, pady=4)
        self.action_bar.pack(fill="x", padx=4, pady=(2, 4))
        self.btn_clear = tk.Button(self.action_bar, text="🧹 Clear History", font=FONT_BODY_BOLD, bg=BG_SUBSURFACE, fg=STATUS_AMBER, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=10, pady=4, cursor="hand2", command=self._on_clear_clicked)
        self.btn_clear.pack(side="left", padx=4)
        self.lbl_count = tk.Label(self.action_bar, text="Showing 0 of 0", font=FONT_BADGE, fg=TEXT_SECONDARY, bg=BG_SURFACE)
        self.lbl_count.pack(side="left", padx=(8, 4))
        self.lbl_status = tk.Label(self.action_bar, text="", font=FONT_BADGE, fg=STATUS_EMERALD, bg=BG_SURFACE)
        self.lbl_status.pack(side="left", padx=6)
        self.btn_export_csv = tk.Button(self.action_bar, text="📤 Export CSV", font=FONT_BODY_BOLD, bg="#0D2535", fg=ACCENT_CYAN, activebackground=BG_HOVER, activeforeground=TEXT_PRIMARY, relief="flat", bd=0, padx=12, pady=4, cursor="hand2", command=self._on_export_click)
        self.btn_export_csv.pack(side="right", padx=4)

    def refresh_scroll_region(self) -> None:
        if self.winfo_exists() and self.history_viewport.winfo_exists():
            self.history_viewport._sync_scroll_state()

    def _on_date_changed(self, val: str) -> None:
        self.date_filter, self._visible_limit = val, self.page_size
        self._render_cards()

    def _on_clear_clicked(self) -> None:
        if self.confirm_clear and not messagebox.askyesno("Clear History", "Permanently delete all lifetime history records?"):
            return
        self.clear_history()

    def _on_export_click(self, file_path: Optional[str] = None) -> Optional[str]:
        csv_text = build_history_csv(self._events)
        try:
            self.clipboard_clear(); self.clipboard_append(csv_text)
        except Exception:
            pass
        target = file_path or filedialog.asksaveasfilename(defaultextension=".csv", initialfile="smart_shutdown_history.csv", filetypes=[("CSV files", "*.csv"), ("All files", "*.*")])
        if not target:
            self.lbl_status.config(text="Copied CSV to clipboard")
            return None
        write_history_csv_file(target, csv_text)
        self.lbl_status.config(text="✓ Exported CSV")
        return str(target)

    def update_kpi_display(self) -> None:
        kpis = compute_history_kpis(self._events)
        self.lbl_kpi_reboots.config(text=f"Total Reboots: {kpis['reboots']}")
        self.lbl_kpi_pauses.config(text=f"User Pauses: {kpis['pauses']}")
        self.lbl_kpi_shutdowns.config(text=f"Clean Shutdowns: {kpis['shutdowns']}")

    def load_events(self, events: Sequence[Dict[str, Any]]) -> None:
        """Replace current timeline list from persisted records and reset pagination."""
        self._events.clear(); self._event_ids.clear()
        for item in events:
            rec = normalize_history_record(item)
            uid = rec.get("event_uid") or ""
            if uid and uid in self._event_ids:
                continue
            if uid: self._event_ids.add(uid)
            self._events.append(rec)
        self._events.sort(key=lambda e: float(e.get("timestamp_epoch") or 0.0), reverse=True)
        self._visible_limit = self.page_size
        self.update_kpi_display(); self._render_cards()

    def append_persisted_event(self, record: Dict[str, Any]) -> bool:
        """Append one persisted event deduplicated by event_uid and refresh UI."""
        rec = normalize_history_record(record)
        uid = rec.get("event_uid") or ""
        if uid and uid in self._event_ids:
            return False
        if uid: self._event_ids.add(uid)
        self._events.insert(0, rec)
        self.update_kpi_display(); self._render_cards()
        return True

    def add_event(self, event_type: str, title: str, timestamp: str = "", reason: str = "", **extra: Any) -> Dict[str, Any]:
        """Add event with real local timestamp (never 'Just now') and optional store write."""
        ts_clean = "" if str(timestamp or "").strip().lower() == "just now" else str(timestamp or "").strip()
        epoch = extra.get("timestamp_epoch") or extra.get("_epoch") or time.time()
        payload = {"event_type": event_type, "category": extra.get("category") or event_type, "title": title, "reason": reason, "timestamp_display": ts_clean, "timestamp_epoch": epoch, **extra}
        norm, ev_in = build_history_input(payload)
        rec = self.history_store.record_event(ev_in) if (self.history_store is not None and not extra.get("persisted")) else norm
        self.append_persisted_event(rec)
        return rec

    def set_subtab(self, subtab_name: str) -> None:
        subtab_lower = subtab_name.lower()
        self.active_subtab, self._visible_limit = subtab_lower, self.page_size
        for tid, btn in self._subtab_buttons.items():
            act = (tid == subtab_lower)
            btn.config(bg="#0D2535" if act else BG_SUBSURFACE, fg=ACCENT_CYAN if act else TEXT_SECONDARY)
        self._render_cards()

    def filter_history(self, query: str) -> None:
        self.search_query, self._visible_limit = query.strip().lower(), self.page_size
        self._render_cards()

    def load_more(self) -> None:
        self._visible_limit += self.page_size
        self._render_cards()

    def clear_history(self) -> None:
        """Clear all history records promptly (no modal dialog) and reset counters."""
        self._events.clear(); self._event_ids.clear(); self._visible_limit = self.page_size
        if self.history_store is not None: self.history_store.clear()
        if self.on_clear is not None: self.on_clear()
        self.lbl_status.config(text="History cleared")
        self.update_kpi_display(); self._render_cards()

    def export_csv(self, file_path: Optional[str] = None) -> str:
        """Export timeline records to CSV string or UTF-8 BOM file without modal dialogs."""
        csv_text = build_history_csv(self._events)
        if file_path: write_history_csv_file(file_path, csv_text)
        return csv_text

    def _render_cards(self) -> None:
        for child in self.cards_frame.winfo_children():
            child.destroy()
        matching = [e for e in self._events if matches_history_filter(e, self.active_subtab, self.search_query, self.date_filter)]
        page, remaining = slice_history_page(matching, self._visible_limit)
        self.lbl_count.config(text=f"Showing {len(page)} of {len(matching)}")
        bind_fn = self.history_viewport.bind_mousewheel
        if not page:
            self.btn_load_more = None; render_empty_state(self.cards_frame, bind_fn)
        else:
            for ev in page:
                render_history_card(self.cards_frame, ev, bind_fn)
            self.btn_load_more = render_load_more_row(self.cards_frame, remaining, self.load_more, bind_fn) if remaining > 0 else None
        self.refresh_scroll_region()
