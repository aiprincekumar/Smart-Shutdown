# -*- coding: utf-8 -*-
"""
core.history: Lifetime SQLite WAL History package public barrel exports.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from core.history.schema import (
    SCHEMA_VERSION,
    CATEGORY_TABLE_MAP,
    CATEGORY_EXTRA_COLS,
    HISTORY_SCHEMA_SQL,
    INSERT_EVENT_SQL,
    UPSERT_META_SQL,
)
from core.history.migration import (
    detect_history_object_type,
    ensure_history_schema,
    rebackfill_log_imports,
)
from core.history.models import (
    HISTORY_CATEGORIES,
    BLOCKER_TITLES,
    HistoryEventInput,
    format_epoch_local,
    normalize_category,
    normalize_history_record,
    prepare_row_payload,
    prepare_table_row,
    compute_history_kpis,
)
from core.history.events import (
    PowerEventOptions,
    BlockerCooldownTracker,
    build_power_event,
    build_blocker_event,
    build_session_event,
    build_pause_event,
    build_recovery_event,
    build_recovery_events,
)
from core.history.store import (
    HistoryStore,
    get_runtime_history_store,
)
from core.history.log_importer import (
    parse_legacy_log_lines,
    import_legacy_log_once,
)
from core.history.dispatch import (
    record_store_event,
    record_grace_event,
    record_app_close_event,
    record_force_close_event,
    record_dpms_event,
    record_settings_change,
    record_startup_event,
    finalize_power_dispatch,
    record_tray_or_hud_event,
    record_lock_event,
    record_abort_script_event,
)

__all__ = [
    "SCHEMA_VERSION",
    "CATEGORY_TABLE_MAP",
    "CATEGORY_EXTRA_COLS",
    "HISTORY_SCHEMA_SQL",
    "INSERT_EVENT_SQL",
    "UPSERT_META_SQL",
    "detect_history_object_type",
    "ensure_history_schema",
    "rebackfill_log_imports",
    "HISTORY_CATEGORIES",
    "BLOCKER_TITLES",
    "HistoryEventInput",
    "format_epoch_local",
    "normalize_category",
    "normalize_history_record",
    "prepare_row_payload",
    "prepare_table_row",
    "compute_history_kpis",
    "PowerEventOptions",
    "BlockerCooldownTracker",
    "build_power_event",
    "build_blocker_event",
    "build_session_event",
    "build_pause_event",
    "build_recovery_event",
    "build_recovery_events",
    "HistoryStore",
    "get_runtime_history_store",
    "parse_legacy_log_lines",
    "import_legacy_log_once",
    "record_store_event",
    "record_grace_event",
    "record_app_close_event",
    "record_force_close_event",
    "record_dpms_event",
    "record_settings_change",
    "record_startup_event",
    "finalize_power_dispatch",
    "record_tray_or_hud_event",
    "record_lock_event",
    "record_abort_script_event",
]
