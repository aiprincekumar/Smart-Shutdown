# -*- coding: utf-8 -*-
"""core.system_metrics: Non-blocking RAM, primary disk, cached GPU, battery, and uptime samplers."""

import math
import os
import shutil
import subprocess
import time
from typing import Any, Dict, Optional
import psutil
from core.coordinator_monitoring import collect_enabled_system_metrics
from core.igpu_probe import IGpuProbe
from core.thermal_sensors import ThermalProbe, collect_thermal_metrics

_BYTES_PER_GB = 1024 ** 3


def _to_gb(value: Any) -> float:
    """Convert byte count to gigabytes rounded to 1 decimal place."""
    return round(float(value) / _BYTES_PER_GB, 1)


def _parse_gpu_float(raw: Any, scale: float = 1.0) -> Optional[float]:
    """Parse numeric GPU metric, treating N/A, unsupported, or non-finite values as None."""
    text = "" if raw is None else str(raw).strip()
    lowered = text.lower()
    if not text or "n/a" in lowered or "not supported" in lowered:
        return None
    try:
        val = float(text) * scale
        return round(val, 1) if math.isfinite(val) else None
    except (TypeError, ValueError):
        return None


def sample_ram_metrics() -> Dict[str, Any]:
    """Sample system virtual memory usage without blocking."""
    try:
        vm = psutil.virtual_memory()
        return {"ram_percent": round(float(vm.percent), 1), "ram_used_gb": _to_gb(vm.used), "ram_total_gb": _to_gb(vm.total)}
    except Exception:
        return {"ram_percent": 0.0, "ram_used_gb": 0.0, "ram_total_gb": 0.0}


def resolve_primary_disk_path() -> str:
    """Resolve the OS primary drive root on Windows or root mount on POSIX."""
    if os.name == "nt":
        drive = os.environ.get("SystemDrive") or os.path.splitdrive(os.path.abspath(os.sep))[0] or "C:"
        return f"{drive.rstrip(chr(92) + '/')}\\"
    return "/"


def sample_disk_metrics(path: Optional[str] = None) -> Dict[str, Any]:
    """Sample disk usage statistics for the primary or specified mount path."""
    try:
        du = psutil.disk_usage(path or resolve_primary_disk_path())
        return {"disk_percent": round(float(du.percent), 1), "disk_used_gb": _to_gb(du.used), "disk_total_gb": _to_gb(du.total)}
    except Exception:
        return {"disk_percent": 0.0, "disk_used_gb": 0.0, "disk_total_gb": 0.0}


class GpuProbe:
    """TTL-cached non-blocking GPU utilization and temperature probe."""

    def __init__(self, cache_ttl_sec: float = 3.0, negative_ttl_sec: float = 60.0) -> None:
        self._cache_ttl_sec, self._negative_ttl_sec = float(cache_ttl_sec), float(negative_ttl_sec)
        self._cached: Dict[str, Any] = {"gpu_percent": None, "gpu_temp_c": None}
        self._next_probe_ts: Optional[float] = None
        self._gputil_unavailable, self._nvidia_smi_checked = False, False
        self._nvidia_smi_path: Optional[str] = None

    def _query_gputil(self) -> Optional[Dict[str, Optional[float]]]:
        """Try reading GPU telemetry via optional GPUtil package."""
        if self._gputil_unavailable:
            return None
        try:
            import GPUtil  # type: ignore
            gpus = GPUtil.getGPUs()
        except ImportError:
            self._gputil_unavailable = True
            return None
        except Exception:
            return None
        if not gpus:
            return None
        return {"gpu_percent": _parse_gpu_float(getattr(gpus[0], "load", None), 100.0), "gpu_temp_c": _parse_gpu_float(getattr(gpus[0], "temperature", None))}

    def _query_nvidia_smi(self) -> Optional[Dict[str, Optional[float]]]:
        """Try reading GPU telemetry via nvidia-smi subprocess without a console window."""
        if not self._nvidia_smi_checked:
            self._nvidia_smi_path = shutil.which("nvidia-smi")
            self._nvidia_smi_checked = True
        if not self._nvidia_smi_path:
            return None
        cmd = [self._nvidia_smi_path, "--query-gpu=utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=0.5, shell=False, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        except Exception:
            return None
        if proc.returncode != 0 or not proc.stdout:
            return None
        first_line = next((ln.strip() for ln in proc.stdout.splitlines() if ln.strip()), "")
        parts = [part.strip() for part in first_line.split(",")]
        return {"gpu_percent": _parse_gpu_float(parts[0]), "gpu_temp_c": _parse_gpu_float(parts[1])} if len(parts) >= 2 else None

    def probe(self) -> Dict[str, Any]:
        """Return cached GPU telemetry or refresh when TTL expires."""
        now = time.monotonic()
        if self._next_probe_ts is not None and now < self._next_probe_ts:
            return dict(self._cached)
        result = self._query_gputil() or self._query_nvidia_smi()
        if result is None or (result.get("gpu_percent") is None and result.get("gpu_temp_c") is None):
            self._cached = {"gpu_percent": None, "gpu_temp_c": None}
            self._next_probe_ts = now + self._negative_ttl_sec
            return dict(self._cached)
        self._cached = result
        self._next_probe_ts = now + self._cache_ttl_sec
        return dict(self._cached)


def sample_battery_metrics() -> Dict[str, Any]:
    """Sample battery charge percentage and AC power state safely."""
    try:
        batt = psutil.sensors_battery()
        if batt is None:
            return {"battery_percent": None, "battery_plugged": None}
        return {"battery_percent": round(float(batt.percent), 1), "battery_plugged": bool(batt.power_plugged)}
    except Exception:
        return {"battery_percent": None, "battery_plugged": None}


def sample_uptime_seconds() -> int:
    """Compute elapsed seconds since OS boot time."""
    try:
        return max(0, int(time.time() - float(psutil.boot_time())))
    except Exception:
        return 0


def collect_system_metrics(
    gpu_probe: Optional[GpuProbe] = None,
    thermal_probe: Optional[ThermalProbe] = None,
    enabled_features: Optional[Dict[str, bool]] = None,
    igpu_probe: Optional[IGpuProbe] = None,
) -> Dict[str, Any]:
    """Collect combined RAM, primary disk, GPU, iGPU, thermal, battery, and system uptime metrics."""
    if enabled_features is not None:
        samplers = {
            "ram": sample_ram_metrics, "disk": sample_disk_metrics, "battery": sample_battery_metrics,
            "uptime": sample_uptime_seconds, "gpu_cls": GpuProbe, "igpu_cls": IGpuProbe,
            "igpu_probe": igpu_probe, "thermal": collect_thermal_metrics,
        }
        return collect_enabled_system_metrics(gpu_probe, thermal_probe, enabled_features, samplers)
    gpu_data = dict((gpu_probe or GpuProbe()).probe())
    igpu_data = dict((igpu_probe or IGpuProbe()).probe())
    therm_data = collect_thermal_metrics(thermal_probe)
    if gpu_data.get("gpu_temp_c") is None and therm_data.get("gpu_temp_c") is not None:
        gpu_data["gpu_temp_c"] = therm_data["gpu_temp_c"]
    return {
        **sample_ram_metrics(), **sample_disk_metrics(), **therm_data,
        **gpu_data, **igpu_data, **sample_battery_metrics(), "uptime_sec": sample_uptime_seconds(),
    }


__all__ = [
    "GpuProbe", "IGpuProbe", "ThermalProbe", "collect_system_metrics", "collect_thermal_metrics",
    "resolve_primary_disk_path", "sample_battery_metrics", "sample_disk_metrics",
    "sample_ram_metrics", "sample_uptime_seconds",
]
