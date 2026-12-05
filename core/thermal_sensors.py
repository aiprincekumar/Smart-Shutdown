# -*- coding: utf-8 -*-
"""core.thermal_sensors: Non-blocking TTL-cached 5-component thermal sensor probe."""

import time, psutil
from typing import Any, Dict, Optional, Tuple
from core.windows_board_battery_thermals import read_lhm_subhardware_thermals, read_windows_battery_temp_c, read_windows_board_temp_c
from core.windows_storage_thermals import read_windows_storage_temp_c
from core.windows_thermal_fallback import can_init_pylhm_computer, parse_temp_c, read_windows_thermal_fallback, refresh_lhm_computer, sanitize_pylhm_atexit, wmi_com_scope

from core.thermal_tier_readers import (
    THERMAL_KEYS, _LHM_ATTRS, _PSUTIL_RULES, _WMI_RULES,
    _empty_thermals, _extract_lhm_temp, _match_sensor_key, _read_wmi_ohm, _safe_attr, _set_max, read_wmi_acpi,
)

def _resolve_enabled_thermal_map(enabled_thermals: Optional[Dict[str, bool]]) -> Dict[str, bool]:
    """Map feature toggles to thermal keys, defaulting to all enabled."""
    return {
        f"{k}_temp_c": (True if enabled_thermals is None else bool(enabled_thermals.get(k, True)))
        for k in ("cpu", "disk", "gpu", "battery", "mobo")
    }


def _merge_thermal_src(merged: Dict[str, Optional[float]], src: Optional[Dict[str, Optional[float]]]) -> None:
    """Fill missing thermal slots in merged from src without overwriting higher-priority tiers."""
    if not src:
        return
    for k in THERMAL_KEYS:
        if merged[k] is None:
            merged[k] = src.get(k)


class ThermalProbe:
    """TTL-cached non-blocking multi-component hardware temperature probe."""

    def __init__(self, cache_ttl_sec: float = 3.0, negative_ttl_sec: float = 60.0) -> None:
        self._cache_ttl_sec, self._negative_ttl_sec = float(cache_ttl_sec), float(negative_ttl_sec)
        self._cached, self._next_probe_ts = _empty_thermals(), None
        self._lhm_unavailable, self._wmi_unavailable, self._lhm_computer = False, False, None
        self._tier_cooldowns: Dict[str, float] = {}

    def _run_subtier(self, tier: str, now: float, fn: Any) -> bool:
        """Run a sub-tier outside cooldown and latch cooldown when it returns falsy."""
        if now < self._tier_cooldowns.get(tier, 0.0): return False
        if fn(): return True
        self._tier_cooldowns[tier] = now + self._negative_ttl_sec
        return False

    def _init_lhm_computer(self, now: float) -> Any:
        """Import and initialize PyLibreHardwareMonitor.Computer lazily with non-admin & atexit guards."""
        if self._lhm_computer is not None:
            return self._lhm_computer
        try: from PyLibreHardwareMonitor import Computer  # type: ignore
        except (ImportError, AttributeError):
            self._lhm_unavailable = True
            return None
        if not can_init_pylhm_computer(Computer):
            self._tier_cooldowns["lhm"] = now + self._negative_ttl_sec
            return None
        try: comp = Computer(IsCpuEnabled=True, IsGpuEnabled=True, IsMotherboardEnabled=True, IsControllerEnabled=True, IsStorageEnabled=True)
        except Exception: comp = None
        sanitize_pylhm_atexit(comp)
        if comp is None or not getattr(comp, "load_sucess", getattr(comp, "load_success", True)):
            self._tier_cooldowns["lhm"] = now + self._negative_ttl_sec
            return None
        self._lhm_computer = comp
        return comp

    def _query_pylhm(self) -> Optional[Dict[str, Optional[float]]]:
        """Try reading component temperatures via optional PyLibreHardwareMonitor."""
        now = time.monotonic()
        if self._lhm_unavailable or now < self._tier_cooldowns.get("lhm", 0.0): return None
        comp = self._init_lhm_computer(now)
        if comp is None:
            return None
        refresh_lhm_computer(comp)
        out = {key: _extract_lhm_temp(_safe_attr(comp, attr), exclude_igpu=(key == "gpu_temp_c")) for key, attr in _LHM_ATTRS}
        if out["mobo_temp_c"] is None: out["mobo_temp_c"] = _extract_lhm_temp(_safe_attr(comp, "controller"))
        read_lhm_subhardware_thermals(comp, out)
        if not any(out[k] is not None for k in THERMAL_KEYS): self._tier_cooldowns["lhm"] = now + self._negative_ttl_sec
        return out

    def _query_wmi(self) -> Optional[Dict[str, Optional[float]]]:
        """Try WMI OHM/ACPI inside a Windows COM apartment scope."""
        if self._wmi_unavailable:
            return None
        now, out = time.monotonic(), _empty_thermals()
        with wmi_com_scope():
            try:
                import wmi  # type: ignore
            except (ImportError, AttributeError):
                self._wmi_unavailable = True
                return None
            self._run_subtier("ohm", now, lambda: _read_wmi_ohm(wmi, out))
            if out["cpu_temp_c"] is None:
                self._run_subtier("acpi", now, lambda: read_wmi_acpi(wmi, out))
        return out

    def _query_pdh(self) -> Optional[Dict[str, Optional[float]]]:
        """Try reading CPU thermal zone temperature via non-admin Windows PDH fallback."""
        now, out = time.monotonic(), _empty_thermals()
        self._run_subtier("pdh", now, lambda: read_windows_thermal_fallback(out))
        return out

    def _query_native_win32(self, merged: Dict[str, Optional[float]], enabled_map: Optional[Dict[str, bool]] = None) -> None:
        """Fill missing disk, mobo, and battery temps via native Win32 probes with cooldowns."""
        now = time.monotonic()
        slots = (
            ("win_disk", "disk_temp_c", read_windows_storage_temp_c),
            ("win_board", "mobo_temp_c", read_windows_board_temp_c),
            ("win_batt", "battery_temp_c", read_windows_battery_temp_c),
        )
        for tier, key, reader in slots:
            if enabled_map is not None and not enabled_map.get(key, True):
                continue
            if merged[key] is None and now >= self._tier_cooldowns.get(tier, 0.0):
                val = reader()
                if val is not None:
                    merged[key] = val
                else:
                    self._tier_cooldowns[tier] = now + self._negative_ttl_sec

    def _query_psutil(self) -> Optional[Dict[str, Optional[float]]]:
        """Query cross-platform psutil.sensors_temperatures() when supported."""
        try:
            groups = psutil.sensors_temperatures() if hasattr(psutil, "sensors_temperatures") else None
        except Exception:
            return None
        if not isinstance(groups, dict) or not groups:
            return None
        out = _empty_thermals()
        for group_name, entries in groups.items():
            key = _match_sensor_key(str(group_name), _PSUTIL_RULES)
            for entry in (entries or ()):
                _set_max(out, key, parse_temp_c(_safe_attr(entry, "current")))
        return out

    def _run_probe_tiers(self, enabled_map: Dict[str, bool], active_keys: list) -> Dict[str, Optional[float]]:
        """Query thermal tiers in priority order for enabled keys only."""
        merged = _empty_thermals()
        for query_fn in (self._query_pylhm, self._query_wmi, self._query_pdh):
            if all(merged[k] is not None for k in active_keys):
                break
            if query_fn == self._query_pdh and (not enabled_map["cpu_temp_c"] or merged.get("cpu_temp_c") is not None):
                continue
            _merge_thermal_src(merged, query_fn())
        if any(enabled_map[k] and merged[k] is None for k in ("disk_temp_c", "mobo_temp_c", "battery_temp_c")):
            self._query_native_win32(merged, enabled_map)
        if not all(merged[k] is not None for k in active_keys):
            _merge_thermal_src(merged, self._query_psutil())
        return {k: (merged[k] if enabled_map[k] else None) for k in THERMAL_KEYS}

    def probe(self, enabled_thermals: Optional[Dict[str, bool]] = None) -> Dict[str, Optional[float]]:
        """Return TTL-cached 5-component thermal readings across fallback tiers."""
        enabled_map = _resolve_enabled_thermal_map(enabled_thermals)
        active_keys = [k for k in THERMAL_KEYS if enabled_map[k]]
        if not active_keys:
            return _empty_thermals()
        now = time.monotonic()
        if self._next_probe_ts is not None and now < self._next_probe_ts:
            return {k: (self._cached[k] if enabled_map[k] else None) for k in THERMAL_KEYS}
        merged = self._run_probe_tiers(enabled_map, active_keys)
        ttl = self._cache_ttl_sec if any(merged[k] is not None for k in active_keys) else self._negative_ttl_sec
        self._cached, self._next_probe_ts = merged, now + ttl
        return dict(self._cached)

def collect_thermal_metrics(probe: Optional[ThermalProbe] = None, enabled_thermals: Optional[Dict[str, bool]] = None) -> Dict[str, Optional[float]]:
    """Collect 5-component thermal metrics via the provided or a temporary ThermalProbe."""
    target = probe or ThermalProbe()
    try:
        return target.probe(enabled_thermals=enabled_thermals)
    except TypeError:
        return target.probe()

__all__ = ["THERMAL_KEYS", "ThermalProbe", "collect_thermal_metrics", "parse_temp_c"]
