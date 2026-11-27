# -*- coding: utf-8 -*-
"""
core.history: Lifetime SQLite WAL History package public barrel exports.
Zero tkinter dependencies; Rule 28 modularity compliant.
Developer: Atul Verma (aiprincekumar / aiprincekumar010100@gmail.com)
"""

from core.history.models import (
    HISTORY_CATEGORIES,
    BLOCKER_TITLES,
    HistoryEventInput,
    format_epoch_local,
    normalize_category,
    normalize_history_record,
    compute_history_kpis,
)
from core.history.events import (
    PowerEventOptions,
    BlockerCooldownTracker,
    build_power_event,
    build_blocker_event,
    build_session_event,
    build_pause_event,
)
from core.history.store import (
    HistoryStore,
    get_runtime_history_store,
)
from core.history.log_importer import (
    parse_legacy_log_lines,
    import_legacy_log_once,
)

__all__ = [
    "HISTORY_CATEGORIES",
    "BLOCKER_TITLES",
    "HistoryEventInput",
    "format_epoch_local",
    "normalize_category",
    "normalize_history_record",
    "compute_history_kpis",
    "PowerEventOptions",
    "BlockerCooldownTracker",
    "build_power_event",
    "build_blocker_event",
    "build_session_event",
    "build_pause_event",
    "HistoryStore",
    "get_runtime_history_store",
    "parse_legacy_log_lines",
    "import_legacy_log_once",
]
