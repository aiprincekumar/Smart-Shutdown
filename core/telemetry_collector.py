# -*- coding: utf-8 -*-
"""
core.telemetry_collector: Non-blocking hardware, network, audio, and process tree telemetry collector.
Department 06 Backend & Systems Engineering / Department 02 Architecture Compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

import time
from typing import Dict, Any, Tuple, Optional
import psutil

from core.config import SettingsConfig
import core.audio as core_audio
import core.process_tree as process_tree
from core.coordinator_monitoring import clear_disabled_hw_telemetry, should_run_system_metrics
from core.igpu_probe import IGpuProbe
from core.monitoring_registry import resolve_enabled_monitors
from core.system_metrics import GpuProbe, collect_system_metrics
from core.thermal_sensors import ThermalProbe

_SYSTEM_METRIC_DEFAULTS = (
    ("ram_percent", 0.0), ("ram_used_gb", 0.0), ("ram_total_gb", 0.0),
    ("disk_percent", 0.0), ("disk_used_gb", 0.0), ("disk_total_gb", 0.0),
    ("gpu_percent", None), ("gpu_temp_c", None), ("igpu_percent", None), ("igpu_temp_c", None), ("cpu_temp_c", None),
    ("disk_temp_c", None), ("battery_temp_c", None), ("mobo_temp_c", None),
    ("battery_percent", None), ("battery_plugged", None), ("uptime_sec", 0),
)


class TelemetryCollector:
    """Stateful collector for real-time CPU, network delta, WASAPI audio, and worker PID telemetry."""

    def __init__(self) -> None:
        try:
            psutil.cpu_percent(interval=None)
        except Exception:
            pass
        try:
            self._prev_net = psutil.net_io_counters()
        except Exception:
            self._prev_net = None
        self._prev_ts: float = time.monotonic()
        self._last_rx_kbps: float = 0.0
        self._last_tx_kbps: float = 0.0
        self._last_total_kb: float = 0.0
        self._gpu_probe: GpuProbe = GpuProbe()
        self._igpu_probe: IGpuProbe = IGpuProbe()
        self._thermal_probe: ThermalProbe = ThermalProbe()

    def _sample_cpu(self) -> float:
        """Read non-blocking system-wide CPU utilization percentage."""
        try:
            val = psutil.cpu_percent(interval=None)
            return max(0.0, round(float(val or 0.0), 1))
        except Exception:
            return 0.0

    def _sample_network(self) -> Tuple[float, float, float]:
        """Compute RX/TX KB/s and combined KB/s over elapsed dt >= 0.2s."""
        now = time.monotonic()
        try:
            curr = psutil.net_io_counters()
        except Exception:
            curr = None
        if curr is None:
            return self._last_rx_kbps, self._last_tx_kbps, self._last_total_kb
        if self._prev_net is None:
            self._prev_net, self._prev_ts = curr, now
            return 0.0, 0.0, 0.0
        dt = now - self._prev_ts
        if dt < 0.2:
            return self._last_rx_kbps, self._last_tx_kbps, self._last_total_kb
        rx_bytes = max(0, int(getattr(curr, "bytes_recv", 0)) - int(getattr(self._prev_net, "bytes_recv", 0)))
        tx_bytes = max(0, int(getattr(curr, "bytes_sent", 0)) - int(getattr(self._prev_net, "bytes_sent", 0)))
        rx_kbps, tx_kbps = max(0.0, round((rx_bytes / 1024.0) / dt, 1)), max(0.0, round((tx_bytes / 1024.0) / dt, 1))
        total_kb = max(0.0, round(rx_kbps + tx_kbps, 1))
        self._prev_net, self._prev_ts = curr, now
        self._last_rx_kbps, self._last_tx_kbps, self._last_total_kb = rx_kbps, tx_kbps, total_kb
        return rx_kbps, tx_kbps, total_kb

    def _sample_process_tree(self) -> Dict[str, Any]:
        """Query non-blocking descendant worker telemetry safely."""
        try:
            res = process_tree.get_process_tree_telemetry()
            if isinstance(res, dict):
                return res
        except Exception:
            pass
        return {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}

    def _sample_audio(self, audio_inhibit_enabled: bool) -> bool:
        """Query WASAPI playback activity only when audio inhibition is enabled."""
        if not audio_inhibit_enabled:
            return False
        try:
            return bool(core_audio.is_audio_stream_active())
        except Exception:
            return False

    def _sample_network_gated(self, enabled: bool) -> Tuple[float, float, float]:
        """Sample network transfer or reset cached counters when net monitor is disabled."""
        if enabled:
            return self._sample_network()
        self._prev_net = None
        self._last_rx_kbps = self._last_tx_kbps = self._last_total_kb = 0.0
        return 0.0, 0.0, 0.0

    def _sample_system_gated(self, enabled: Dict[str, bool]) -> Dict[str, Any]:
        """Collect enabled system metrics or return static defaults when all are disabled."""
        if not should_run_system_metrics(enabled):
            return dict(_SYSTEM_METRIC_DEFAULTS)
        try:
            data = collect_system_metrics(self._gpu_probe, self._thermal_probe, enabled_features=enabled, igpu_probe=self._igpu_probe)
        except TypeError:
            try:
                data = collect_system_metrics(self._gpu_probe, self._thermal_probe, enabled_features=enabled)
            except TypeError:
                data = collect_system_metrics(self._gpu_probe, self._thermal_probe)
        return clear_disabled_hw_telemetry(data, enabled)

    def sample(self, config: SettingsConfig) -> Dict[str, Any]:
        """Collect one unified snapshot of enabled hardware, network, audio, and process-tree telemetry."""
        enabled = resolve_enabled_monitors(config)
        cpu_percent = self._sample_cpu() if enabled["cpu"] else 0.0
        net_rx_kbps, net_tx_kbps, net_total_kb = self._sample_network_gated(enabled["net"])
        tree = self._sample_process_tree() if enabled["tree"] else {"active_pids": [], "worker_count": 0, "memory_mb": 0, "is_tree_busy": False}
        audio_enabled = bool(enabled["audio"] and getattr(config, "audio_inhibit_enabled", True))
        audio_active = self._sample_audio(audio_enabled)

        snapshot = {
            "cpu_percent": cpu_percent, "cpu_threshold": float(getattr(config, "cpu_threshold_pct", 15.0)),
            "net_rx_kbps": net_rx_kbps, "net_tx_kbps": net_tx_kbps, "net_total_kb": net_total_kb,
            "net_threshold": float(getattr(config, "network_threshold_kb", 50.0)),
            "audio_active": audio_active, "audio_inhibit_enabled": audio_enabled,
            "active_pids": list(tree.get("active_pids", [])), "worker_count": int(tree.get("worker_count", 0)),
            "memory_mb": int(tree.get("memory_mb", 0)), "is_tree_busy": bool(tree.get("is_tree_busy", False)),
            "monitoring_features": dict(enabled),
        }
        snapshot.update(self._sample_system_gated(enabled))
        return snapshot


def normalize_telemetry_defaults(hw: Optional[Dict[str, Any]], config: SettingsConfig) -> Dict[str, Any]:
    """Normalize hardware telemetry dict with config-synced monitor flags and defaults."""
    enabled = resolve_enabled_monitors(config)
    out = clear_disabled_hw_telemetry(hw, enabled) if hw else {}
    audio_enabled = bool(enabled["audio"] and getattr(config, "audio_inhibit_enabled", True))
    out["audio_inhibit_enabled"] = audio_enabled
    out["monitoring_features"] = dict(enabled)
    if not audio_enabled:
        out["audio_active"] = False
    for key, val in (("audio_active", False), ("worker_count", 0), ("memory_mb", 0), ("is_tree_busy", False), ("active_pids", [])):
        out.setdefault(key, list(val) if isinstance(val, list) else val)
    for key, default_val in _SYSTEM_METRIC_DEFAULTS:
        out.setdefault(key, default_val)
    return out


def describe_hardware_block(hw: Dict[str, Any], config: SettingsConfig) -> Optional[Dict[str, Any]]:
    """Describe active audio/CPU/network inhibitor with tripped resource and thresholds."""
    if not hw:
        return None
    enabled = resolve_enabled_monitors(config)
    if enabled["audio"] and bool(getattr(config, "audio_inhibit_enabled", True)) and bool(hw.get("audio_active", False)):
        return {"blocker_key": "audio_active", "tripped_resource": "audio", "details": "Active WASAPI audio stream", "metric_value": 1.0, "threshold_value": 1.0}
    cpu_pct = float(hw.get("cpu_percent", 0.0) or 0.0) if enabled["cpu"] else 0.0
    net_kb = float(hw.get("net_total_kb", 0.0) or 0.0) if enabled["net"] else 0.0
    cpu_th, net_th = float(getattr(config, "cpu_threshold_pct", 15.0)), float(getattr(config, "network_threshold_kb", 50.0))
    cpu_hit = bool(enabled["cpu"] and cpu_pct >= cpu_th)
    net_hit = bool(enabled["net"] and net_kb >= net_th and (net_kb > 0.0 or net_th > 0.0))
    if not cpu_hit and not net_hit:
        return None
    if cpu_hit and net_hit:
        res, details, m_val, t_val = "cpu_and_network_busy", f"cpu_and_network_busy: CPU {cpu_pct:.1f}% >= {cpu_th:.1f}%, Net {net_kb:.1f} KB/s >= {net_th:.1f} KB/s", cpu_pct, cpu_th
    elif cpu_hit:
        res, details, m_val, t_val = "cpu_busy", f"cpu_busy: CPU {cpu_pct:.1f}% >= {cpu_th:.1f}%", cpu_pct, cpu_th
    else:
        res, details, m_val, t_val = "network_busy", f"network_busy: Net {net_kb:.1f} KB/s >= {net_th:.1f} KB/s", net_kb, net_th
    return {
        "blocker_key": "hardware_busy", "tripped_resource": res, "details": details,
        "metric_value": m_val, "threshold_value": t_val,
        "cpu_percent": cpu_pct, "cpu_threshold": cpu_th, "net_total_kb": net_kb, "net_threshold": net_th,
    }


def evaluate_hardware_block(hw: Dict[str, Any], config: SettingsConfig) -> Optional[str]:
    """Return inhibition reason ('audio_active' or 'hardware_busy') if enabled limits are exceeded."""
    desc = describe_hardware_block(hw, config)
    return str(desc["blocker_key"]) if desc else None


__all__ = ["TelemetryCollector", "describe_hardware_block", "evaluate_hardware_block", "normalize_telemetry_defaults"]
