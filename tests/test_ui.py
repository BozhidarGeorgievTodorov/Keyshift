"""Qt smoke tests: no real system hook or startup entry is created."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch, Mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
from keyshift.model import Key, Mapping, Settings, load_settings
from keyshift.ui import MainWindow, CaptureDialog, SettingsDialog, STYLE


class FakeEngine:
    def __init__(self):
        self.mappings = []
        self.captured = None
        self.error = None
        self.capturing = False

    def configure(self, mappings):
        self.mappings = list(mappings)

    def begin_capture(self, window):
        self.capturing = True

    def end_capture(self):
        self.capturing = False

    def take_capture(self):
        key, self.captured = self.captured, None
        return key

    def take_error(self):
        error, self.error = self.error, None
        return error


class UiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(STYLE)

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = Path(self.temp.name) / "settings.json"
        self.source = Key(0x53, False, "Numpad Decimal")
        self.target = Key(0x34, False, ".")
        self.mapping = Mapping(self.source, self.target)
        self.engine = FakeEngine()
        with patch("keyshift.ui.startup_enabled", return_value=False):
            self.window = MainWindow(self.engine, Settings(True, (self.mapping,)), self.path, Path("keyshift.py"))
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.error_timer.stop()
        self.window.quitting = True
        self.window.close()
        self.temp.cleanup()

    def test_toggle_remove_and_persist(self):
        self.assertEqual(self.engine.mappings, [self.mapping])
        self.window.toggle.click()
        self.assertFalse(self.engine.mappings)
        self.assertFalse(load_settings(self.path).enabled)
        self.window.toggle.click()
        self.assertEqual(self.engine.mappings, [self.mapping])
        self.window.table.selectRow(0)
        self.window.remove.click()
        self.assertFalse(self.engine.mappings)
        self.assertEqual(self.window.pages.currentIndex(), 0)
        self.assertEqual(load_settings(self.path).mappings, ())

    def test_capture_and_validate(self):
        dialog = CaptureDialog(self.engine, [], self.window)
        dialog.show()
        dialog.start_capture(0)
        self.engine.captured = self.source
        dialog.poll()
        self.assertEqual(dialog.keys[0], self.source)
        dialog.start_capture(1)
        self.engine.captured = self.target
        dialog.poll()
        self.assertTrue(dialog.add.isEnabled())
        dialog.add.click()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)
        self.assertEqual(dialog.mapping, self.mapping)
        self.assertFalse(self.engine.capturing)

    def test_capture_combo_and_display(self):
        dash = Key(0x35, False, "-")
        underscore = Key(0x35, False, "-", ("Shift",))
        dialog = CaptureDialog(self.engine, [], self.window)
        dialog.show()
        dialog.start_capture(0)
        self.engine.captured = dash
        dialog.poll()
        dialog.start_capture(1)
        self.engine.captured = underscore
        dialog.poll()
        self.assertEqual(dialog.buttons[1].text(), "Shift + -")
        dialog.add.click()
        self.assertEqual(dialog.mapping, Mapping(dash, underscore))
        self.window.mappings.append(dialog.mapping)
        self.window.refresh_table()
        self.assertEqual(self.window.table.item(1,2).text(), "Shift + -")

    def test_duplicate_mapping_stays_in_dialog(self):
        dialog = CaptureDialog(self.engine, [self.mapping], self.window)
        dialog.keys = [self.source, Key(1, False, "Escape")]
        dialog.refresh()
        dialog.add.click()
        self.assertIsNone(dialog.mapping)
        self.assertIn("already", dialog.status.text())
        dialog.reject()

    def settings_dialog(self):
        with patch("keyshift.ui.startup_enabled", return_value=False):
            return SettingsDialog(self.window)

    def test_create_shortcut(self):
        dialog = self.settings_dialog()
        with patch("keyshift.ui.QStandardPaths.writableLocation", return_value=self.temp.name), \
                patch("keyshift.ui.create_shortcut") as create:
            dialog.shortcut_button.click()
            create.assert_called_once_with(Path(self.temp.name) / "Keyshift.lnk", Path("keyshift.py"))
            self.assertIn("created", dialog.notice.text())
        dialog.close()

    def test_existing_shortcut_is_not_overwritten_without_confirmation(self):
        dialog = self.settings_dialog()
        (Path(self.temp.name) / "Keyshift.lnk").touch()
        with patch("keyshift.ui.QStandardPaths.writableLocation", return_value=self.temp.name), \
                patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No), \
                patch("keyshift.ui.create_shortcut") as create:
            dialog.shortcut_button.click()
            create.assert_not_called()
        dialog.close()

    def test_default_close_exits(self):
        self.assertFalse(self.window.close_to_tray)
        event = QCloseEvent()
        with patch.object(self.window, "quit") as quit_app:
            self.window.closeEvent(event)
            self.assertTrue(event.isAccepted())
            quit_app.assert_called_once()

    def test_close_to_tray_hides_and_can_reopen(self):
        self.window.close_to_tray = True
        self.window.tray = Mock()
        event = QCloseEvent()
        with patch.object(self.window, "quit") as quit_app:
            self.window.closeEvent(event)
            self.assertFalse(event.isAccepted())
            self.assertFalse(self.window.isVisible())
            quit_app.assert_not_called()
        self.window.show_window()
        self.assertTrue(self.window.isVisible())

    def test_close_to_tray_falls_back_to_exit_without_tray(self):
        self.window.close_to_tray = True
        self.window.tray = None
        event = QCloseEvent()
        with patch.object(self.window, "quit") as quit_app:
            self.window.closeEvent(event)
            self.assertTrue(event.isAccepted())
            quit_app.assert_called_once()

    def test_minimize_stays_in_taskbar_and_reopens(self):
        self.window.tray = Mock()
        self.window.close_to_tray = True
        self.window.showMinimized()
        self.app.processEvents()
        self.assertTrue(self.window.isMinimized())
        self.assertTrue(self.window.isVisible())
        self.window.show_window()
        self.assertFalse(self.window.isMinimized())
        self.assertTrue(self.window.isVisible())

    def test_close_preference_saved_from_settings(self):
        self.window.tray = Mock()
        dialog = self.settings_dialog()
        self.assertTrue(dialog.exit_radio.isChecked())
        dialog.tray_radio.click()
        self.assertTrue(self.window.close_to_tray)
        self.assertTrue(load_settings(self.path).close_to_tray)
        self.assertEqual(self.engine.mappings, [self.mapping])
        dialog.exit_radio.click()
        self.assertFalse(load_settings(self.path).close_to_tray)
        dialog.close()

    def test_exit_from_settings_invokes_quit(self):
        dialog = self.settings_dialog()
        with patch.object(self.window, "quit") as quit_app:
            dialog.exit_application()
            # Exit is explicit even when the close preference is keep-running.
            quit_app.assert_called_once()
        self.assertEqual(dialog.result(), QDialog.DialogCode.Accepted)

    def test_engine_error_pauses(self):
        self.engine.error = "Injection refused"
        self.window.poll_error()
        self.assertFalse(self.window.enabled)
        self.assertFalse(self.engine.mappings)
        self.assertIn("Injection refused", self.window.notice.text())


if __name__ == "__main__":
    unittest.main()
