# -*- coding: utf-8 -*-
"""tests.test_responsive_lazy_tabs: ResponsiveLayoutController lazy inactive tab and target_size tests."""

import tkinter as tk
from types import SimpleNamespace
import unittest
from unittest.mock import MagicMock

import gui.responsive_controller as rc


class TestResponsiveLazyTabsAndTargetSize(unittest.TestCase):
    """Battery 2: Verify ResponsiveLayoutController lazy inactive tabs, sync_active_tab, and target_size."""

    def test_lazy_tab_dispatch_sync_active_tab_and_redundant_resize_dedup(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            root.title_bar = MagicMock()
            root.tab_decks = {
                name: MagicMock()
                for name in ("dashboard", "telemetry", "logs", "history", "settings")
            }
            root.current_tab = "dashboard"
            ctrl = rc.ResponsiveLayoutController(root, debounce_ms=80)

            ctrl.on_configure(SimpleNamespace(widget=root, width=600, height=480))
            self.assertIsNotNone(ctrl._after_id)
            m_wide = ctrl.flush(target_size=(1280, 800))
            self.assertIsNotNone(m_wide)
            self.assertIsNone(ctrl._after_id)
            self.assertEqual((m_wide.width, m_wide.height, m_wide.tier), (1280, 800, "wide"))
            root.title_bar.apply_responsive_metrics.assert_called_once_with(m_wide)
            root.tab_decks["dashboard"].apply_responsive_metrics.assert_called_once_with(m_wide)
            for hidden in ("telemetry", "logs", "history", "settings"):
                root.tab_decks[hidden].apply_responsive_metrics.assert_not_called()
                self.assertIn(hidden, ctrl._pending_tab_metrics)

            ctrl.sync_active_tab("telemetry")
            root.tab_decks["telemetry"].apply_responsive_metrics.assert_called_once_with(m_wide)
            self.assertNotIn("telemetry", ctrl._pending_tab_metrics)

            root.current_tab = "telemetry"
            ctrl.flush(target_size=(780, 520))
            self.assertEqual(root.tab_decks["telemetry"].apply_responsive_metrics.call_count, 2)
            self.assertEqual(root.tab_decks["dashboard"].apply_responsive_metrics.call_count, 1)
            ctrl.flush(target_size=(1280, 800))
            ctrl.sync_active_tab("dashboard")
            self.assertEqual(root.tab_decks["dashboard"].apply_responsive_metrics.call_count, 1)
        finally:
            if root.winfo_exists():
                root.destroy()

    def test_seed_100pct_dpi_still_flushes_unsynced_active_tab_once(self) -> None:
        root = tk.Tk()
        root.withdraw()
        try:
            root.title_bar = MagicMock()
            root.tab_decks = {"dashboard": MagicMock(), "telemetry": MagicMock()}
            root.current_tab = "dashboard"
            ctrl = rc.ResponsiveLayoutController(root, debounce_ms=80)
            rc.apply_initial_dpi_layout(root, size=(780, 520), dpi_scale=1.0, dpi_aware=False)
            root.tab_decks["dashboard"].apply_responsive_metrics.assert_not_called()

            m1 = ctrl.flush(target_size=(780, 520))
            self.assertIsNotNone(m1)
            root.tab_decks["dashboard"].apply_responsive_metrics.assert_called_once_with(m1)
            m2 = ctrl.flush(target_size=(780, 520))
            self.assertEqual(m2, m1)
            root.tab_decks["dashboard"].apply_responsive_metrics.assert_called_once()
        finally:
            if root.winfo_exists():
                root.destroy()


if __name__ == "__main__":
    unittest.main()
