"""Qt smoke tests: no real system hook or startup entry is created."""
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
from keyshift.model import Key, Mapping, Settings, load_settings
from keyshift.ui import MainWindow, CaptureDialog, STYLE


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

    def test_duplicate_mapping_stays_in_dialog(self):
        dialog = CaptureDialog(self.engine, [self.mapping], self.window)
        dialog.keys = [self.source, Key(1, False, "Escape")]
        dialog.refresh()
        dialog.add.click()
        self.assertIsNone(dialog.mapping)
        self.assertIn("already", dialog.status.text())
        dialog.reject()

    def test_create_shortcut(self):
        with patch("keyshift.ui.QStandardPaths.writableLocation", return_value=self.temp.name), \
                patch("keyshift.ui.create_shortcut") as create:
            self.window.shortcut_button.click()
            create.assert_called_once_with(Path(self.temp.name) / "Keyshift.lnk", Path("keyshift.py"))
            self.assertIn("created", self.window.notice.text())

    def test_existing_shortcut_is_not_overwritten_without_confirmation(self):
        (Path(self.temp.name) / "Keyshift.lnk").touch()
        with patch("keyshift.ui.QStandardPaths.writableLocation", return_value=self.temp.name), \
                patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.No), \
                patch("keyshift.ui.create_shortcut") as create:
            self.window.shortcut_button.click()
            create.assert_not_called()

    def test_engine_error_pauses(self):
        self.engine.error = "Injection refused"
        self.window.poll_error()
        self.assertFalse(self.window.enabled)
        self.assertFalse(self.engine.mappings)
        self.assertIn("Injection refused", self.window.notice.text())


if __name__ == "__main__":
    unittest.main()
