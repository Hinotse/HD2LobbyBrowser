"""Offline checks. Never invoke Steam, the game or real join requests."""

import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from PySide6.QtCore import Qt, QTimer
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QPushButton

from overlay.discovery import can_join, core, join_url, read, save, scan
from overlay.rooms import Labels, age_text, filtered, options, search_terms
from overlay.sample import sample
from overlay.session import GameSession
from overlay.window import HOTKEY_ID, Combo, Orbit, Toggle, application


class Logic(unittest.TestCase):
    def setUp(self):
        self.rows = sample()["rooms"]
        for r in self.rows:
            r["_terms"] = search_terms(r)

    def test_scope_and_filters(self):
        rows = filtered(self.rows, options())
        self.assertEqual(len(rows), 9)
        self.assertEqual([r["region"] for r in rows[:6]], ["AS"] * 6)
        f = options({"levels": [9, 8, 11, -1], "sos": True, "region": "AS", "steam": True})
        self.assertEqual([r["diff"] for r in filtered(rows, f)], [9, 8])
        f = options({"search": "  northStar   democracy "})
        self.assertEqual(len(filtered(rows, f)), 1)
        name = Labels("tw").mission(rows[0])
        self.assertTrue(name and not name.isascii())
        self.assertEqual(filtered(rows, options({"search": name}))[0], rows[0])
        self.assertEqual(filtered(rows, options({"planet": 0})), [])
        self.assertEqual(filtered(rows, options({"region": "all", "sort": "ping"}))[-1]["ping"], None)
        self.assertEqual(filtered(rows, options({"sort": "hard"}))[0]["diff"], 10)
        self.assertEqual(age_text(3650), "1h 00m")

    def test_join_targets(self):
        row = self.rows[0]
        with self.assertRaises(ValueError):
            join_url(row, "1")
        row.update(lobby="109775242222222222")
        self.assertEqual(
            join_url(row, "76561198000000000"),
            "steam://joinlobby/553850/109775242222222222/76561198000000000",
        )
        row.update(host="76561198000000002")
        self.assertTrue(join_url(row, "1").endswith("/76561198000000002"))
        for invalid in ("0", "001", "1&x", "-2", "1\n", "123/456", str(2**64)):
            with self.assertRaises(ValueError):
                join_url(dict(row, host=invalid), "1")
        for bad in ({"mine": True}, {"members": 4}, {"members": 0}, {"privacy": 1}, {"session": False}):
            self.assertFalse(can_join(dict(row, **bad)))

    def test_profile(self):
        self.assertEqual(options({"levels": None, "planet": 900}), options())
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "settings.json"
            f = options({"search": "多語言", "levels": [8, 10]})
            save(path, f)
            self.assertEqual(read(path), f)
            path.write_text("{")
            self.assertEqual(read(path), {})

    def test_no_steam(self):
        with patch.object(core, "steam_running", return_value=False):
            self.assertEqual(scan(), {"error": "steam"})

    def test_start_timeout(self):
        session = GameSession(42)
        self.assertFalse(session.finished(False, 221))
        self.assertTrue(session.finished(False, 222))

    def test_process_restart_grace(self):
        session = GameSession(0)
        self.assertFalse(session.finished(True, 10))
        self.assertFalse(session.finished(False, 14))
        self.assertFalse(session.finished(True, 16))
        self.assertFalse(session.finished(False, 25))
        self.assertFalse(session.finished(False, 27))
        self.assertTrue(session.finished(False, 28))

    def test_assets(self):
        self.assertGreater(len(core.PLANETS), 250)
        self.assertGreater(len(core.MISSION_HASH_EN), 100)
        self.assertTrue(core.VAR_LABELS and core.ENV_LABELS)


class Desktop(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = application()

    def setUp(self):
        self.win = win = Orbit(testing=True)
        win.setAttribute(Qt.WA_DontShowOnScreen)
        win.show()
        win.scope = None
        win.accept(sample())
        self.app.processEvents()

    def tearDown(self):
        self.win.close()
        self.win.deleteLater()
        self.app.processEvents()

    def test_settings_menu_and_reset(self):
        w = self.win
        QTest.mouseClick(w.panel.findChildren(QPushButton, "level")[8], Qt.LeftButton)
        self.assertEqual(w.f["levels"], [9])
        QTest.mouseClick(w.panel.findChildren(Toggle)[1], Qt.LeftButton)
        self.assertEqual(len(w.model.rows), 1)

        def save_first():
            menu = QApplication.activePopupWidget()
            menu.actions()[4].trigger()
            menu.close()

        QTimer.singleShot(50, save_first)
        w.presets()
        self.assertIn("1", w.config["presets"])
        w.reset()
        self.app.processEvents()
        self.assertEqual(len(w.model.rows), 9)
        w.set_options(options(w.config["presets"]["1"]))
        self.assertEqual(len(w.model.rows), 1)
        w.language("tw")
        self.assertEqual(w.t.language, "tw")

    def test_join_request(self):
        w = self.win
        row = w.selected()
        row.update(lobby="109775242222222222", host="76561198000000001")
        with patch.object(core, "game_running", return_value=True), patch("os.startfile") as send:
            QTest.keyClick(w.view, Qt.Key_Return)
            send.assert_called_once_with(
                "steam://joinlobby/553850/109775242222222222/76561198000000001"
            )
            w.join()
            send.assert_called_once()

    def test_double_click(self):
        w = self.win
        idx = w.model.index(1)
        w.model.rows[1].update(lobby="109775242222222222", host="76561198000000001")
        viewport = w.view.viewport()
        pos = w.view.visualRect(idx).center()
        with patch.object(core, "game_running", return_value=True), patch("os.startfile") as send:
            QTest.mouseClick(viewport, Qt.LeftButton, pos=pos)
            QTest.mouseDClick(viewport, Qt.LeftButton, pos=pos)
            send.assert_called_once_with(
                "steam://joinlobby/553850/109775242222222222/76561198000000001"
            )

    def test_refresh_behavior(self):
        w = self.win
        w.view.setCurrentIndex(w.model.index(4))
        key = w.selected()["lobby"]
        fresh = sample()
        fresh["rooms"][4]["age"] = 1
        w.accept(fresh)
        self.assertEqual(w.selected()["lobby"], key)
        w.accept({"error": "steam"})
        self.assertEqual(w.selected()["lobby"], key)
        w.search.setText("no such room")
        self.assertTrue(w.empty.isVisible())
        w.accept(sample())
        w.again()
        self.app.processEvents()
        self.assertTrue(w.view.isVisible())
        w.finished_at = time.monotonic() - 40
        with patch.object(w, "refresh") as refresh:
            w.testing = False
            try:
                w.hide()
                w.tick()
                refresh.assert_not_called()
                w.show()
                w.tick()
                refresh.assert_called_once()
            finally:
                w.testing = True

    def test_hidden_game_session(self):
        w = self.win
        with patch.object(core, "game_running", return_value=True):
            w.hotkey = "F6"
            w.follow_game()
            w.hotkey = ""
            self.assertFalse(w.isVisible())
            self.assertTrue(w.session.seen)
            self.assertFalse(w.exit_requested)
        with patch.object(core, "game_running", return_value=False):
            w.tick()
            self.assertFalse(w.exit_requested)
            w.session.missing_since -= 5
            w.tick()
            self.assertTrue(w.exit_requested)

    def test_hotkey(self):
        import ctypes

        w = self.win
        w.register()
        if not w.hotkey:
            self.skipTest("Both shortcut combinations are already registered")
        self.assertEqual(w.hotkey, "F6")
        for visible in (False, True):
            ctypes.windll.user32.PostMessageW(ctypes.c_void_p(int(w.winId())), 0x312, HOTKEY_ID, 0)
            QTest.qWait(60)
            self.assertEqual(w.isVisible(), visible)

    def test_stale_results_cannot_join(self):
        w = self.win
        w.model.stamp = time.time() - 200
        with patch("os.startfile") as send, patch.object(w, "refresh") as refresh:
            w.join()
            send.assert_not_called()
            refresh.assert_called_once()

    def test_controls_fit(self):
        w = self.win
        for lang in ("tw", "en", "zh"):
            w.language(lang)
            w.resize(945, 634)
            self.app.processEvents()
            for combo in w.panel.findChildren(Combo):
                self.assertTrue(combo.parentWidget().rect().contains(combo.geometry()))
            self.assertGreater(w.view.viewport().width(), 640)


if __name__ == "__main__":
    unittest.main()
