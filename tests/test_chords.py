"""Tests for physical shortcut capture, dispatch and native batch recovery."""
import ctypes
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

from keyshift.model import (Key, Mapping, Settings, RemapState, CaptureState,
                            chord_events, load_settings, save_settings,
                            validate_mappings)
from keyshift.windows import Engine, KeyboardEvent, normalize_identity

LEFT_SHIFT = Key(0x2A, False, "Left Shift")
RIGHT_SHIFT = Key(0x36, False, "Right Shift")
LEFT_CTRL = Key(0x1D, False, "Left Ctrl")
RIGHT_CTRL = Key(0x1D, True, "Right Ctrl")
ALT = Key(0x38, False, "Left Alt")
DASH = Key(0x35, False, "-")
UNDERSCORE = Key(0x35, False, "-", ("Shift",))
F2 = Key(0x3C, False, "F2")
C = Key(0x2E, False, "C")
COPY = Key(0x2E, False, "C", ("Ctrl",))
S = Key(0x1F, False, "S")
SAVE_AS = Key(0x1F, False, "S", ("Ctrl", "Shift"))


class ChordTests(unittest.TestCase):
    def setUp(self):
        self.state = RemapState()
        self.events = []
        self.batches = []

    def emit(self, key, down):
        self.events.append((key.identity, down))
        return True

    def batch(self, sequence):
        self.batches.append([(key.identity, down) for key, down in sequence])
        return True

    def event(self, key, down):
        return self.state.event(key.identity, down, self.emit, self.batch)

    def test_right_shift_normalization(self):
        self.assertEqual(normalize_identity(0x36, True, 0xA1), RIGHT_SHIFT.identity)
        self.assertEqual(normalize_identity(0x36, False, 0xA1), RIGHT_SHIFT.identity)
        self.assertEqual(normalize_identity(0x36, True, 0x10), RIGHT_SHIFT.identity)
        self.assertEqual(normalize_identity(0x36, True, 0xFF), (0x36, True))
        self.assertEqual(normalize_identity(0x1D, True, 0xA3), RIGHT_CTRL.identity)

    def test_bare_dash_to_underscore(self):
        self.state.configure([Mapping(DASH, UNDERSCORE)])
        self.assertTrue(self.event(DASH, True))
        self.assertTrue(self.event(DASH, False))
        self.assertEqual(self.batches, [[(LEFT_SHIFT.identity, True),
                                         (DASH.identity, True), (DASH.identity, False),
                                         (LEFT_SHIFT.identity, False)]])
        self.assertFalse(self.state.visible_modifiers)
        self.assertFalse(self.state.chords)

    def test_exact_chord_wins_over_plain_and_restores_right_shift(self):
        self.state.configure([Mapping(DASH, UNDERSCORE), Mapping(UNDERSCORE, DASH)])
        self.assertFalse(self.event(RIGHT_SHIFT, True))
        self.assertTrue(self.event(DASH, True))
        self.assertEqual(self.batches[0], [(RIGHT_SHIFT.identity, False),
                                          (DASH.identity, True), (DASH.identity, False),
                                          (RIGHT_SHIFT.identity, True)])
        self.assertEqual(self.state.visible_modifiers, {RIGHT_SHIFT.identity})
        self.assertFalse(self.event(RIGHT_SHIFT, False))
        self.assertTrue(self.event(DASH, True))  # key repeat after modifier release
        self.assertEqual(self.batches[1], [(DASH.identity, True), (DASH.identity, False)])
        self.assertTrue(self.event(DASH, False))
        self.assertFalse(self.state.visible_modifiers)

    def test_both_shift_keys_are_restored(self):
        self.state.configure([Mapping(UNDERSCORE, DASH)])
        self.event(RIGHT_SHIFT, True)
        self.event(LEFT_SHIFT, True)
        self.event(DASH, True)
        self.assertEqual(self.batches[0], [(LEFT_SHIFT.identity, False),
                                          (RIGHT_SHIFT.identity, False),
                                          (DASH.identity, True), (DASH.identity, False),
                                          (RIGHT_SHIFT.identity, True),
                                          (LEFT_SHIFT.identity, True)])

    def test_f2_copy_with_right_ctrl_already_down(self):
        self.state.configure([Mapping(F2, COPY)])
        self.event(RIGHT_CTRL, True)
        self.event(F2, True)
        self.event(F2, False)
        self.assertEqual(self.batches, [[(C.identity, True), (C.identity, False)]])
        self.assertEqual(self.state.visible_modifiers, {RIGHT_CTRL.identity})

    def test_multimodifier_chord(self):
        self.state.configure([Mapping(F2, SAVE_AS)])
        self.event(F2, True)
        self.event(F2, False)
        self.assertEqual(self.batches[0], [(LEFT_CTRL.identity, True),
                                          (LEFT_SHIFT.identity, True),
                                          (S.identity, True), (S.identity, False),
                                          (LEFT_SHIFT.identity, False),
                                          (LEFT_CTRL.identity, False)])

    def test_extra_modifier_does_not_match_exact_combo(self):
        self.state.configure([Mapping(UNDERSCORE, DASH)])
        self.event(LEFT_SHIFT, True)
        self.event(LEFT_CTRL, True)
        self.assertFalse(self.event(DASH, True))
        self.event(LEFT_CTRL, False)
        self.assertFalse(self.event(DASH, True))  # cannot change rule mid-press
        self.assertFalse(self.event(DASH, False))
        self.assertTrue(self.event(DASH, True))
        self.assertEqual(len(self.batches), 1)

    def test_plain_mapping_preserves_ambient_modifiers(self):
        self.state.configure([Mapping(F2, C)])
        self.event(LEFT_SHIFT, True)
        self.event(F2, True)
        self.event(F2, False)
        self.assertEqual(self.events, [(C.identity, True), (C.identity, False)])
        self.assertFalse(self.batches)

    def test_no_recursive_mapping(self):
        self.state.configure([Mapping(F2, COPY), Mapping(COPY, DASH)])
        self.event(F2, True)
        self.event(F2, False)
        self.assertEqual(len(self.batches), 1)
        self.assertIn((C.identity, True), self.batches[0])

    def test_failed_chord_suppresses_repeat_and_release(self):
        self.state.configure([Mapping(F2, COPY)])
        fail = Mock(return_value=False)
        self.assertTrue(self.state.event(F2.identity, True, self.emit, fail))
        self.assertTrue(self.state.failed)
        self.assertTrue(self.state.event(F2.identity, True, self.emit, fail))
        self.assertTrue(self.state.event(F2.identity, False, self.emit, fail))
        fail.assert_called_once()

    def test_capture_right_shift_and_chord(self):
        capture = CaptureState()
        self.assertIsNone(capture.event(RIGHT_SHIFT, True))
        self.assertEqual(capture.event(RIGHT_SHIFT, False), RIGHT_SHIFT)
        self.assertIsNone(capture.event(RIGHT_SHIFT, True))
        self.assertIsNone(capture.event(DASH, True))
        self.assertIsNone(capture.event(RIGHT_SHIFT, False))
        self.assertEqual(capture.event(DASH, False), UNDERSCORE)

    def test_capture_multimodifier_and_repeat(self):
        capture = CaptureState()
        for key in (RIGHT_CTRL, LEFT_SHIFT, S, S):
            self.assertIsNone(capture.event(key, True))
        self.assertIsNone(capture.event(S, False))
        self.assertIsNone(capture.event(LEFT_SHIFT, False))
        self.assertEqual(capture.event(RIGHT_CTRL, False), SAVE_AS)

    def test_settings_upgrade(self):
        old = {"version":1,"enabled":True,"close_to_tray":True,"mappings":[
            {"source":{"scan":54,"extended":True,"label":"Key 36 E0"},
             "target":{"scan":53,"extended":False,"label":"-"}}]}
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "settings.json"
            path.write_text(json.dumps(old))
            self.assertEqual(load_settings(path), Settings(True, (Mapping(RIGHT_SHIFT,DASH),),True))
            value = Settings(True, (Mapping(DASH, UNDERSCORE), Mapping(UNDERSCORE,DASH)),True)
            save_settings(path, value)
            self.assertEqual(load_settings(path), value)
            self.assertEqual(json.loads(path.read_text())["version"], 2)

    def test_validation(self):
        validate_mappings([Mapping(DASH, UNDERSCORE), Mapping(UNDERSCORE,DASH)])
        with self.assertRaises(ValueError):
            validate_mappings([Mapping(DASH,DASH)])
        with self.assertRaises(ValueError):
            validate_mappings([Mapping(UNDERSCORE,DASH), Mapping(UNDERSCORE,F2)])
        with self.assertRaises(ValueError):
            Key(0x35,False,"-",("Shift","Shift")).validate()

    def test_partial_batch_repairs_pressed_modifiers_and_base(self):
        engine = Engine.__new__(Engine)
        engine.state = self.state
        engine.error = None
        # Ctrl down + C down accepted; remaining release events rejected.
        engine._send_batch = Mock(side_effect=[2,2])
        self.assertFalse(engine._emit_batch(chord_events(COPY, set())))
        repair = engine._send_batch.call_args_list[1].args[0]
        self.assertEqual([(k.identity,d) for k,d in repair],
                         [(C.identity,False),(LEFT_CTRL.identity,False)])
        self.assertFalse(engine.state.pending_release)

    def test_partial_release_of_real_shift_restores_it(self):
        engine = Engine.__new__(Engine)
        engine.state = self.state
        engine.state.visible_modifiers = {RIGHT_SHIFT.identity}
        engine._send_batch = Mock(side_effect=[1,1])
        self.assertFalse(engine._emit_batch(chord_events(DASH,{RIGHT_SHIFT.identity})))
        repair = engine._send_batch.call_args_list[1].args[0]
        self.assertEqual([(k.identity,d) for k,d in repair], [(RIGHT_SHIFT.identity,True)])

    def test_partial_batch_failed_repair_retries_release(self):
        engine = Engine.__new__(Engine)
        engine.state = self.state
        engine.error = None
        engine._send_batch = Mock(side_effect=[2,0])
        self.assertFalse(engine._emit_batch(chord_events(COPY,set())))
        self.assertEqual(set(engine.state.pending_release), {C.identity,LEFT_CTRL.identity})
        self.assertTrue(engine.state.release_all(self.emit))
        self.assertFalse(engine.state.pending_release)

    def test_native_hook_captures_combo_and_ignores_injected_events(self):
        engine = Engine.__new__(Engine)
        engine.state = self.state
        engine.capture = CaptureState()
        engine.capture_window = 100
        engine.capture_swallowed = {}
        engine.captured = None
        engine.hook = None
        engine.foreground = lambda: 100
        engine.next = Mock(return_value=0)
        engine._label = lambda scan, ext: "Right Shift" if scan == 0x36 else "-"
        def hook(scan,vk,flags,down):
            e = KeyboardEvent(vk,scan,flags,0,0)
            return engine._hook_proc(0,0x100 if down else 0x101,ctypes.addressof(e))
        self.assertEqual(hook(0x36,0xA1,0x01,True),1)
        self.assertEqual(hook(0x35,0xBD,0x10,True),0)
        self.assertEqual(hook(0x35,0xBD,0,True),1)
        self.assertEqual(hook(0x35,0xBD,0,False),1)
        self.assertEqual(hook(0x36,0xA1,0x01,False),1)
        self.assertEqual(engine.captured,UNDERSCORE)
        self.assertFalse(engine.capture_swallowed)

if __name__ == "__main__":
    unittest.main()
