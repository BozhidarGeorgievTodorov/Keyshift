import ctypes
from pathlib import Path
import tempfile
import unittest

from keyshift.model import Key, Mapping, Settings, RemapState, validate_mappings, load_settings, save_settings
from keyshift.windows import Input, KeyboardEvent, KeyInput

DECIMAL = Key(0x53, False, "Numpad Decimal")
DELETE = Key(0x53, True, "Delete")
PERIOD = Key(0x34, False, ".")
CAPS = Key(0x3A, False, "Caps Lock")
ESCAPE = Key(1, False, "Escape")


class ModelTests(unittest.TestCase):
    def setUp(self):
        self.state = RemapState()
        self.state.configure([Mapping(DECIMAL, PERIOD)])
        self.events = []

    def emit(self, key, down):
        self.events.append((key, down))
        return True

    def event(self, key, down):
        return self.state.event(key.identity, down, self.emit)

    def test_decimal_not_delete(self):
        self.assertFalse(self.event(DELETE, True))
        self.assertFalse(self.event(DELETE, False))
        self.assertTrue(self.event(DECIMAL, True))
        self.assertTrue(self.event(DECIMAL, False))
        self.assertEqual(self.events, [(PERIOD, True), (PERIOD, False)])

    def test_repeat(self):
        self.event(DECIMAL, True)
        self.event(DECIMAL, True)
        self.event(DECIMAL, False)
        self.assertEqual(self.events, [(PERIOD, True), (PERIOD, True), (PERIOD, False)])

    def test_unmatched_up_is_forwarded(self):
        self.assertFalse(self.event(DECIMAL, False))
        self.assertFalse(self.events)

    def test_many_sources_same_target(self):
        self.state.configure([Mapping(DECIMAL, PERIOD), Mapping(CAPS, PERIOD)])
        self.event(DECIMAL, True)
        self.event(CAPS, True)
        self.event(DECIMAL, False)
        self.assertEqual(self.events, [(PERIOD, True), (PERIOD, True)])
        self.event(CAPS, False)
        self.assertEqual(self.events[-1], (PERIOD, False))

    def test_release_all(self):
        self.event(DECIMAL, True)
        self.assertTrue(self.state.release_all(self.emit))
        self.assertEqual(self.events[-1], (PERIOD, False))
        self.assertFalse(self.state.held)
        self.assertFalse(self.state.counts)

    def test_failed_initial_injection_forwards_whole_press(self):
        self.assertFalse(self.state.event(DECIMAL.identity, True, lambda *_: False))
        self.assertTrue(self.state.failed)
        self.assertFalse(self.event(DECIMAL, True))
        self.assertFalse(self.event(DECIMAL, False))
        self.assertFalse(self.events)
        # New presses remain ordinary while the error is awaiting the UI pause.
        self.assertFalse(self.event(DECIMAL, True))
        self.assertFalse(self.event(DECIMAL, False))
        self.state.failed = False
        self.assertTrue(self.event(DECIMAL, True))

    def test_failed_release_retried_on_pause(self):
        self.event(DECIMAL, True)
        self.assertTrue(self.state.event(DECIMAL.identity, False, lambda *_: False))
        self.assertTrue(self.state.pending_release)
        self.assertTrue(self.state.release_all(self.emit))
        self.assertFalse(self.state.pending_release)
        self.assertEqual(self.events[-1], (PERIOD, False))

    def test_duplicate_identity_rejected(self):
        with self.assertRaises(ValueError):
            validate_mappings([Mapping(DECIMAL, PERIOD), Mapping(Key(0x53, False, "Other"), ESCAPE)])
        validate_mappings([Mapping(DECIMAL, PERIOD), Mapping(DELETE, ESCAPE)])

    def test_same_key_rejected(self):
        with self.assertRaises(ValueError):
            validate_mappings([Mapping(DECIMAL, DECIMAL)])

    def test_settings_round_trip(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            self.assertEqual(load_settings(path), Settings())
            value = Settings(False, (Mapping(DECIMAL, PERIOD), Mapping(DELETE, ESCAPE)))
            save_settings(path, value)
            self.assertEqual(load_settings(path), value)
            self.assertFalse(path.with_suffix(".tmp").exists())

    def test_old_settings_migrate_without_changing_mappings(self):
        import json
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            value = Settings(False, (Mapping(DECIMAL, PERIOD),), True)
            save_settings(path, value)
            data = json.loads(path.read_text(encoding="utf-8"))
            del data["close_to_tray"]
            path.write_text(json.dumps(data), encoding="utf-8")
            migrated = load_settings(path)
            self.assertEqual(migrated, Settings(False, (Mapping(DECIMAL, PERIOD),), False))
            save_settings(path, value)
            self.assertEqual(load_settings(path), value)

    def test_invalid_settings_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text('{"version": 1, "enabled": "true", "mappings": []}')
            with self.assertRaises(ValueError):
                load_settings(path)

    def test_native_struct_sizes(self):
        x64 = ctypes.sizeof(ctypes.c_void_p) == 8
        self.assertEqual(ctypes.sizeof(Input), 40 if x64 else 28)
        self.assertEqual(ctypes.sizeof(KeyboardEvent), 24 if x64 else 20)
        self.assertEqual(ctypes.sizeof(KeyInput), 24 if x64 else 16)


if __name__ == "__main__":
    unittest.main()
