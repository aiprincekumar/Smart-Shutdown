# -*- coding: utf-8 -*-
"""
gui.components.telemetry_specs: Pure presentation-model specs and card formatters
for TelemetryView's 12 real-time telemetry cards (zero tkinter imports).
Department 05 Frontend & Desktop Engineering / Rule 28 Modularity Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from dataclasses import dataclass
from functools import partial
from typing import Any, Callable, Dict, Optional, Tuple, Union

from gui.components.health_summary import (
    ai_pill_color, format_ai_card, format_audio_card, format_cpu_card,
    format_net_card, format_process_tree_card, merge_health_telemetry,
)
from gui.components.health_system_cards import (
    format_battery_card, format_disk_card, format_gpu_card, format_ram_card,
    format_uptime_card, pick_metric, to_float, to_nonneg_int,
)
from gui.components.monitoring_visibility import are_thermals_enabled
from gui.components.status_resolver import resolve_input_activity_state
from gui.components.telemetry_thermal_specs import (
    THERMAL_DEFAULTS, THERMAL_TEMP_FIELDS, enrich_thermal_sub_text,
    format_gpu_usage_pill, format_mobo_card, pick_any_metric, resolve_temp_status,
)
from gui.theme import ACCENT_CYAN, ACCENT_PURPLE, STATUS_AMBER, STATUS_CRIMSON, STATUS_EMERALD, STATUS_SLATE


@dataclass(frozen=True)
class TelemetryCardSpec:
    """Immutable specification for one Tab 2 real-time telemetry card."""

    key: str
    title: str
    initial_pill: str
    initial_pill_color: str
    initial_metric: str
    sub_text: str
    kind: str


@dataclass(frozen=True)
class FormattedTelemetryCard:
    """Normalized presentation output for a single formatted telemetry card."""

    metric_text: str
    pill_text: str
    pill_color: str
    sub_text: str
    indicator_val: Union[float, bool]
    temp_pill_text: Optional[str] = None
    temp_pill_color: Optional[str] = None


TELEMETRY_CARD_SPECS: Tuple[TelemetryCardSpec, ...] = (
    TelemetryCardSpec("cpu", "⚡ CPU Activity", "SAFE", STATUS_EMERALD, "Current: 0.0% | Peak: 0.0% | Limit: 15.0%", "Usage % · Temp 0–100°C", "spark_cpu"),
    TelemetryCardSpec("net", "🌐 Network Transfer", "IDLE", STATUS_SLATE, "↓ 0.0 KB/s  ↑ 0.0 KB/s", "", "spark_net"),
    TelemetryCardSpec("ai", "🤖 Antigravity Task", "READY", STATUS_EMERALD, "[ ✨ Ready ] All Done", "AI Engine: Monitored Subagent Tasks", "spark_state"),
    TelemetryCardSpec("audio", "🔊 Audio Stream", "SILENT", STATUS_EMERALD, "[ 🔇 Silent ]", "WASAPI Audio Endpoint Monitor", "spark_state"),
    TelemetryCardSpec("tree", "🌳 Process Tree", "IDLE", STATUS_EMERALD, "Idle", "Descendant Process Tree Monitor", "spark_state"),
    TelemetryCardSpec("inactivity", "⏱️ User Inactivity", "IDLE", STATUS_SLATE, "0.0s / 60s", "Physical Input Hook & Threshold", "spark_pct"),
    TelemetryCardSpec("ram", "🧠 RAM Usage", "N/A", STATUS_SLATE, "0.0/0.0 GB (0%)", "Physical System Memory", "spark_pct"),
    TelemetryCardSpec("disk", "💾 Disk Usage", "N/A", STATUS_SLATE, "0/0 GB (0%)", "Primary OS Drive Capacity", "spark_pct"),
    TelemetryCardSpec("gpu", "🎮 GPU & Temp", "N/A", STATUS_SLATE, "Unavailable", "GPU Utilization & Core Temp", "spark_pct"),
    TelemetryCardSpec("battery", "🔋 Battery / Power", "AC", STATUS_SLATE, "AC (No Battery)", "Power Source & Charge Level", "spark_pct"),
    TelemetryCardSpec("mobo", "🖥️ Motherboard", "N/A", STATUS_SLATE, "Board Temp: Unavailable", "Board Sensor · Temp 0–100°C", "spark_pct"),
    TelemetryCardSpec("uptime", "🕒 System Uptime", "INIT", STATUS_SLATE, "0m 00s", "Elapsed OS Boot Session", "spark_state"),
)

_INACTIVITY_PILL_COLORS: Dict[str, str] = {
    "AWAY": STATUS_EMERALD, "ACTIVE": STATUS_EMERALD, "AUDIO": STATUS_AMBER, "IDLE": STATUS_SLATE,
}

_SYSTEM_PILL_TABLES: Dict[str, Tuple[Callable[[Dict[str, Any]], Tuple[str, str, Any]], str, Dict[str, str]]] = {
    "ram": (format_ram_card, "Physical System Memory", {STATUS_SLATE: "N/A", STATUS_CRIMSON: "CRIT", STATUS_AMBER: "WARN", STATUS_EMERALD: "OK"}),
    "disk": (format_disk_card, "Primary OS Drive Capacity", {STATUS_SLATE: "N/A", STATUS_CRIMSON: "CRIT", STATUS_AMBER: "WARN", STATUS_EMERALD: "OK"}),
    "gpu": (format_gpu_card, "GPU Utilization & Core Temp", {STATUS_SLATE: "N/A", STATUS_CRIMSON: "CRIT", STATUS_AMBER: "WARN", STATUS_EMERALD: "OK"}),
    "battery": (format_battery_card, "Power Source & Charge Level", {STATUS_SLATE: "AC", STATUS_CRIMSON: "LOW", STATUS_AMBER: "WARN", STATUS_EMERALD: "OK"}),
    "uptime": (format_uptime_card, "Elapsed OS Boot Session", {STATUS_SLATE: "INIT", STATUS_EMERALD: "LIVE"}),
}


def merge_telemetry_snapshot(store: Dict[str, Any], incoming: Dict[str, Any]) -> Dict[str, Any]:
    """Merge partial telemetry into store while keeping AI and Process Tree decoupled."""
    if not incoming:
        return store
    merge_health_telemetry(store, incoming)
    for key, default in THERMAL_DEFAULTS.items():
        store.setdefault(key, default)
    if "active_sessions_count" in incoming and "active_count" not in incoming:
        store["active_count"] = incoming["active_sessions_count"]
    elif "active_count" in incoming and "active_sessions_count" not in incoming:
        store["active_sessions_count"] = incoming["active_count"]
    return store


def format_telemetry_cpu(data: Dict[str, Any], peak: float = 0.0) -> Tuple[FormattedTelemetryCard, float]:
    """Format CPU Activity metrics, updated peak load, and SAFE/HIGH + temp pills."""
    cpu_val = max(0.0, to_float(pick_metric(data, "cpu_percent", "cpu_pct"), 0.0))
    new_peak = max(float(peak), cpu_val)
    limit = to_float(pick_metric(data, "cpu_threshold", "cpu_limit"), 15.0)
    _, color, ratio, cpu_safe = format_cpu_card({**data, "cpu_threshold": limit})
    therm_on = are_thermals_enabled(data)
    t_txt, t_col = resolve_temp_status(data.get("cpu_temp_c")) if therm_on else (None, None)
    sub = enrich_thermal_sub_text("cpu", data) if therm_on else "Usage %"
    card = FormattedTelemetryCard(
        f"Current: {cpu_val:.1f}% | Peak: {new_peak:.1f}% | Limit: {limit:.1f}%",
        "SAFE" if cpu_safe else "HIGH", color, sub,
        min(1.0, max(0.0, ratio)), t_txt, t_col,
    )
    return card, new_peak


def format_telemetry_net(data: Dict[str, Any]) -> FormattedTelemetryCard:
    """Format Network Transfer RX/TX throughput readout and IDLE/ACTIVE status pill."""
    rx_kb = max(0.0, to_float(pick_any_metric(data, ("net_rx_kbps", "download_kb", "net_download_kb")), 0.0))
    tx_kb = max(0.0, to_float(pick_any_metric(data, ("net_tx_kbps", "upload_kb", "net_upload_kb")), 0.0))
    net_total = max(0.0, to_float(pick_metric(data, "net_total_kb", "net_kb_s"), rx_kb + tx_kb))
    _, _, ratio, net_idle = format_net_card({**data, "net_total_kb": net_total})
    pill_text, pill_color = ("IDLE", STATUS_SLATE) if net_idle else ("ACTIVE", ACCENT_CYAN)
    return FormattedTelemetryCard(
        f"↓ {rx_kb:.1f} KB/s  ↑ {tx_kb:.1f} KB/s", pill_text, pill_color, "", min(1.0, max(0.0, ratio)),
    )


def format_telemetry_ai(data: Dict[str, Any]) -> FormattedTelemetryCard:
    """Format Antigravity Task card reusing format_ai_card and session counters."""
    metric_text, chip_color, dot_active, _ = format_ai_card(data)
    sessions = to_nonneg_int(pick_metric(data, "active_sessions_count", "active_count"), 0)
    sub_text = f"Active Sessions: {sessions} | Subagents" if sessions > 0 else "AI Engine: Monitored Subagent Tasks"
    if chip_color == ACCENT_PURPLE:
        pill_text, pill_color = "WAITING", ACCENT_PURPLE
    elif dot_active:
        pill_text, pill_color = "WORKING", ai_pill_color(chip_color, dot_active)
    else:
        pill_text, pill_color = "READY", STATUS_EMERALD
    return FormattedTelemetryCard(metric_text, pill_text, pill_color, sub_text, dot_active)


def format_telemetry_audio(data: Dict[str, Any]) -> FormattedTelemetryCard:
    """Format Audio Stream card reusing format_audio_card."""
    metric_text, pill_color, active = format_audio_card(data)
    pill_text = "DISABLED" if pill_color == STATUS_SLATE else ("PLAYING" if active else "SILENT")
    return FormattedTelemetryCard(metric_text, pill_text, pill_color, "WASAPI Audio Endpoint Monitor", active)


def format_telemetry_tree(data: Dict[str, Any]) -> FormattedTelemetryCard:
    """Format Process Tree card strictly decoupled from AI subagent_count."""
    metric_text, pill_color, busy = format_process_tree_card(data)
    return FormattedTelemetryCard(metric_text, "BUSY" if busy else "IDLE", pill_color, "Descendant Process Tree Monitor", busy)


def format_telemetry_inactivity(data: Dict[str, Any]) -> FormattedTelemetryCard:
    """Format User Inactivity readout, normalized progress bar, and unified pill."""
    raw_idle = pick_metric(data, "idle_sec", "user_inactivity_sec")
    raw_thresh = pick_metric(data, "idle_threshold", "inactivity_threshold_sec")
    idle_sec = max(0.0, to_float(raw_idle, 0.0))
    idle_thresh = max(0.0, to_float(raw_thresh, 60.0))
    audio_active = bool(data.get("audio_inhibit_enabled", True)) and bool(data.get("audio_active", False))
    status = resolve_input_activity_state(
        state_name=data.get("state"),
        idle_sec=None if raw_idle is None else idle_sec,
        idle_threshold=idle_thresh,
        audio_active=audio_active,
        has_user_input=data.get("has_user_input"),
    )
    fill = min(1.0, max(0.0, idle_sec / max(1.0, idle_thresh)))
    return FormattedTelemetryCard(
        metric_text=f"{idle_sec:.1f}s / {idle_thresh:.0f}s",
        pill_text=status,
        pill_color=_INACTIVITY_PILL_COLORS.get(status, STATUS_SLATE),
        sub_text="Physical Input Hook & Threshold",
        indicator_val=fill,
    )


def format_telemetry_mobo(data: Dict[str, Any]) -> FormattedTelemetryCard:
    """Format Motherboard thermal card with LIVE/N/A/OFF and temperature status pills."""
    if not are_thermals_enabled(data):
        return FormattedTelemetryCard("Thermal Sensors Off", "OFF", STATUS_SLATE, "Thermal Probe Disabled", False, None, None)
    metric, pill, p_col, t_txt, t_col, ratio = format_mobo_card(data)
    return FormattedTelemetryCard(metric, pill, p_col, enrich_thermal_sub_text("mobo", data), ratio, t_txt, t_col)


def _format_system_card(key: str, data: Dict[str, Any]) -> FormattedTelemetryCard:
    """Format one system card (RAM, Disk, GPU, Battery, or Uptime) via SSOT formatters."""
    formatter, sub_text, pill_map = _SYSTEM_PILL_TABLES[key]
    therm_on = are_thermals_enabled(data)
    src = {**data, "gpu_temp_c": None} if (key == "gpu" and not therm_on) else data
    metric_text, color, indicator_val = formatter(src)
    pill_text, pill_color = format_gpu_usage_pill(src) if key == "gpu" else (pill_map.get(color, "N/A"), color)
    temp_field = THERMAL_TEMP_FIELDS.get(key)
    t_txt, t_col = resolve_temp_status(data.get(temp_field)) if (temp_field and therm_on) else (None, None)
    if temp_field is not None:
        sub_text = enrich_thermal_sub_text(key, data) if therm_on else ("GPU Utilization" if key == "gpu" else sub_text)
    return FormattedTelemetryCard(metric_text, pill_text, pill_color, sub_text, indicator_val, t_txt, t_col)


TELEMETRY_CARD_FORMATTERS: Dict[str, Callable[[Dict[str, Any]], FormattedTelemetryCard]] = {
    "net": format_telemetry_net, "ai": format_telemetry_ai,
    "audio": format_telemetry_audio, "tree": format_telemetry_tree,
    "inactivity": format_telemetry_inactivity,
    "ram": partial(_format_system_card, "ram"), "disk": partial(_format_system_card, "disk"),
    "gpu": partial(_format_system_card, "gpu"), "battery": partial(_format_system_card, "battery"),
    "mobo": format_telemetry_mobo, "uptime": partial(_format_system_card, "uptime"),
}

__all__ = [
    "TelemetryCardSpec", "FormattedTelemetryCard", "TELEMETRY_CARD_SPECS",
    "TELEMETRY_CARD_FORMATTERS", "merge_telemetry_snapshot", "format_telemetry_cpu",
    "format_telemetry_net", "format_telemetry_ai", "format_telemetry_audio",
    "format_telemetry_tree", "format_telemetry_inactivity", "format_telemetry_mobo",
]
