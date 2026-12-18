"""Windows keyboard and startup integration. No keyboard events are recorded."""
from __future__ import annotations

import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess

from .model import Key, Mapping, RemapState, CaptureState, MODIFIER_KEYS, modifier_key
from .shortcuts import windowed_launch

# Fixed-width types keep the Win32 layouts correct on both 32- and 64-bit Python.
DWORD = c.c_uint32
WORD = c.c_uint16
LONG = c.c_int32
ULONG_PTR = c.c_size_t
LRESULT = c.c_ssize_t


class KeyboardEvent(c.Structure):
    _fields_ = [("vkCode", DWORD), ("scanCode", DWORD), ("flags", DWORD),
                ("time", DWORD), ("dwExtraInfo", ULONG_PTR)]


class KeyInput(c.Structure):
    _fields_ = [("wVk", WORD), ("wScan", WORD), ("dwFlags", DWORD),
                ("time", DWORD), ("dwExtraInfo", ULONG_PTR)]


class MouseInput(c.Structure):
    # The largest union member determines the native INPUT structure size.
    _fields_ = [("dx", LONG), ("dy", LONG), ("mouseData", DWORD),
                ("dwFlags", DWORD), ("time", DWORD), ("dwExtraInfo", ULONG_PTR)]


class HardwareInput(c.Structure):
    _fields_ = [("uMsg", DWORD), ("wParamL", WORD), ("wParamH", WORD)]


class InputUnion(c.Union):
    _fields_ = [("ki", KeyInput), ("mi", MouseInput), ("hi", HardwareInput)]


class Input(c.Structure):
    _fields_ = [("type", DWORD), ("data", InputUnion)]


NUMPAD = {0x47: "Numpad 7", 0x48: "Numpad 8", 0x49: "Numpad 9",
          0x4B: "Numpad 4", 0x4C: "Numpad 5", 0x4D: "Numpad 6",
          0x4F: "Numpad 1", 0x50: "Numpad 2", 0x51: "Numpad 3",
          0x52: "Numpad 0", 0x53: "Numpad Decimal", 0x37: "Numpad *",
          0x4A: "Numpad -", 0x4E: "Numpad +"}
SPECIAL = {(0x1C, True): "Numpad Enter", (0x35, True): "Numpad /",
           (0x1D, False): "Left Ctrl", (0x1D, True): "Right Ctrl",
           (0x38, False): "Left Alt", (0x38, True): "Right Alt",
           (0x2A, False): "Left Shift", (0x36, False): "Right Shift"}


MODIFIER_VKS = {(0x1D, False): 0xA2, (0x1D, True): 0xA3,
                (0x38, False): 0xA4, (0x38, True): 0xA5,
                (0x2A, False): 0xA0, (0x36, False): 0xA1}


def normalize_identity(scan, extended, vk_code):
    # Some Windows low-level hooks report Right Shift with a spurious E0.
    # Check VK_RSHIFT so unrelated extended/fake scan codes retain identity.
    if scan == 0x36 and vk_code in (0x10, 0xA1):
        return scan, False
    return scan, extended


def bind(dll, name, result, *args):
    fn = getattr(dll, name)
    fn.restype = result
    fn.argtypes = args
    return fn


class Engine:
    """Install the low-level hook on the Qt GUI thread (its Windows message loop).

    Only configured physical keys are modified. Capture is explicit, temporary,
    limited to the active editor window, and stores just the selected key.
    """

    def __init__(self):
        self.state = RemapState()
        self.hook = None
        self.capture_window = None
        self.capture = None
        self.capture_swallowed = {}
        self.captured = None
        self.error = None
        self.user = c.WinDLL("user32", use_last_error=True)
        self.kernel = c.WinDLL("kernel32", use_last_error=True)
        callback = c.WINFUNCTYPE(LRESULT, c.c_int, c.c_size_t, c.c_ssize_t)
        self.callback = callback(self._hook_proc)  # Keep the callback alive.
        self.install = bind(self.user, "SetWindowsHookExW", c.c_void_p,
                            c.c_int, callback, c.c_void_p, DWORD)
        self.uninstall = bind(self.user, "UnhookWindowsHookEx", w.BOOL, c.c_void_p)
        self.next = bind(self.user, "CallNextHookEx", LRESULT, c.c_void_p,
                         c.c_int, c.c_size_t, c.c_ssize_t)
        self.module = bind(self.kernel, "GetModuleHandleW", c.c_void_p, w.LPCWSTR)
        self.foreground = bind(self.user, "GetForegroundWindow", c.c_void_p)
        self.send = bind(self.user, "SendInput", w.UINT, w.UINT,
                         c.POINTER(Input), c.c_int)
        self.name = bind(self.user, "GetKeyNameTextW", c.c_int, LONG,
                         w.LPWSTR, c.c_int)
        self.async_key_state = bind(self.user, "GetAsyncKeyState", c.c_short, c.c_int)

    def _ensure_hook(self):
        if not self.hook:
            self.state.seed_modifiers(identity for identity, vk in MODIFIER_VKS.items()
                                      if self.async_key_state(vk) & 0x8000)
            self.hook = self.install(13, self.callback, self.module(None), 0)
            if not self.hook:
                raise c.WinError(c.get_last_error())

    def _remove_hook(self):
        if self.hook and self.uninstall(self.hook):
            self.hook = None
        elif self.hook:
            raise c.WinError(c.get_last_error())

    def configure(self, mappings: list[Mapping]):
        self.state.configure([])
        if not self.state.release_all(self._emit):
            self.error = "Windows rejected a key release. Release any held keys."
        self.state.failed = False
        if mappings:
            self._ensure_hook()
            self.state.configure(mappings)
        elif self.capture_window is None and not self.capture_swallowed:
            self._remove_hook()

    def begin_capture(self, window: int):
        self.capture_window = window
        self.capture = CaptureState()
        self.captured = None
        try:
            self._ensure_hook()
        except Exception:
            self.capture_window = None
            raise

    def end_capture(self):
        self.capture_window = self.capture = self.captured = None
        # A cancelled capture may still have a key held. Swallow its release
        # as well, even after the dialog closes.
        if not self.state.rules and not self.capture_swallowed:
            self._remove_hook()

    def take_capture(self):
        key = self.captured
        self.captured = None
        return key

    def take_error(self):
        error = self.error
        self.error = None
        if not self.state.rules and self.capture_window is None and not self.capture_swallowed and self.hook:
            try:
                self._remove_hook()
            except OSError as exc:
                error = error or str(exc)
        if self.state.failed:
            self.state.failed = False
            return error or "Windows did not accept a replacement key."
        return error

    def close(self):
        self.capture_window = self.capture = self.captured = None
        try:
            self.configure([])
        finally:
            self._remove_hook()

    @staticmethod
    def _input(key, down):
        flags = 0x0008 | (0x0001 if key.extended else 0) | (0 if down else 0x0002)
        value = Input()
        value.type = 1  # INPUT_KEYBOARD
        value.data.ki = KeyInput(0, key.scan, flags, 0, 0)
        return value

    def _emit(self, key: Key, down: bool) -> bool:
        value = self._input(key, down)
        return self.send(1, c.byref(value), c.sizeof(Input)) == 1

    def _send_batch(self, events):
        if not events:
            return 0
        values = (Input * len(events))(*(self._input(key, down) for key, down in events))
        return int(self.send(len(events), values, c.sizeof(Input)))

    def _emit_batch(self, events):
        # SendInput inserts the sequence serially, avoiding a long-lived
        # synthetic Ctrl/Alt/Shift between other user key presses.
        count = self._send_batch(events)
        if count == len(events):
            return True

        # A partial injection can leave a newly pressed modifier or base key
        # down. Reconstruct the accepted prefix and undo its outstanding changes.
        baseline = set(self.state.visible_modifiers)
        visible = set(baseline)
        pressed = {}
        for key, down in events[:count]:
            identity = key.identity
            if identity in MODIFIER_KEYS:
                if down:
                    visible.add(identity)
                else:
                    visible.discard(identity)
            elif down:
                pressed[identity] = key
            else:
                pressed.pop(identity, None)
        repair = [(key, False) for key in pressed.values()]
        repair += [(modifier_key(identity), False) for identity in sorted(visible - baseline)]
        repair += [(modifier_key(identity), True) for identity in sorted(baseline - visible)]
        repaired = self._send_batch(repair)
        for key, down in repair[:repaired]:
            if key.identity in MODIFIER_KEYS:
                if down:
                    visible.add(key.identity)
                else:
                    visible.discard(key.identity)
            elif not down:
                pressed.pop(key.identity, None)
        self.state.visible_modifiers = visible
        # Retry failed releases when the app pauses/exits. A physical modifier
        # that could not be restored remains the user's physical key to release.
        self.state.pending_release.update(pressed)
        for identity in visible - baseline:
            self.state.pending_release[identity] = modifier_key(identity)
        if repaired != len(repair):
            self.error = "Windows rejected part of a shortcut. Release all held keys; Keyshift will pause."
        return False

    def _label(self, scan: int, extended: bool) -> str:
        if not extended and scan in NUMPAD:
            return NUMPAD[scan]
        if (scan, extended) in SPECIAL:
            return SPECIAL[(scan, extended)]
        buffer = c.create_unicode_buffer(100)
        self.name((scan << 16) | (int(extended) << 24), buffer, len(buffer))
        return buffer.value or f"Key {scan:02X}{' E0' if extended else ''}"

    def _hook_proc(self, code, message, pointer):
        try:
            if code == 0 and pointer and message in (0x100, 0x101, 0x104, 0x105):
                event = c.cast(pointer, c.POINTER(KeyboardEvent)).contents
                # Generated input is always forwarded, so mappings cannot recurse.
                if not event.flags & 0x10:
                    scan, extended = normalize_identity(int(event.scanCode),
                                                       bool(event.flags & 0x01),
                                                       int(event.vkCode))
                    identity = (scan, extended)
                    down = message in (0x100, 0x104)
                    if identity in self.capture_swallowed:
                        if not down:
                            key = self.capture_swallowed.pop(identity)
                            if self.capture is not None and self.capture_window is not None:
                                if self.foreground() == self.capture_window:
                                    result = self.capture.event(key, False)
                                    if result is not None:
                                        self.captured = result
                                        self.capture_window = None
                                        self.capture = None
                                else:
                                    self.capture_window = self.capture = None
                        return 1
                    if (down and self.capture_window is not None
                            and self.capture is not None
                            and self.foreground() == self.capture_window
                            and 1 <= scan <= 255
                            and event.vkCode not in (0x13, 0x2C, 0xE5, 0xE7)
                            and identity not in ((0x2A, True), (0x36, True))):
                        key = Key(scan, extended, self._label(scan, extended))
                        self.capture_swallowed[identity] = key
                        self.capture.event(key, True)
                        return 1
                    if self.state.event(identity, down, self._emit, self._emit_batch):
                        return 1
        except Exception:
            # Never propagate a Python exception through a native callback.
            self.error = "Keyboard hook failed; remapping will be paused."
            self.state.rules = {}
        return self.next(self.hook, code, message, pointer)


class SingleInstance:
    def __init__(self):
        self.kernel = c.WinDLL("kernel32", use_last_error=True)
        create = bind(self.kernel, "CreateMutexW", c.c_void_p, c.c_void_p,
                      w.BOOL, w.LPCWSTR)
        self.close_handle = bind(self.kernel, "CloseHandle", w.BOOL, c.c_void_p)
        c.set_last_error(0)
        self.handle = create(None, False, r"Local\Keyshift")
        error = c.get_last_error()
        if not self.handle:
            raise c.WinError(error)
        self.acquired = error != 183
        if not self.acquired:
            self.close()

    def close(self):
        if self.handle:
            self.close_handle(self.handle)
            self.handle = None


RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def startup_enabled() -> bool:
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY) as key:
            winreg.QueryValueEx(key, "Keyshift")
        return True
    except FileNotFoundError:
        return False


def set_startup(enabled: bool, launcher: Path) -> None:
    """Register a visible, user-controlled startup entry only when requested."""
    import winreg
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, RUN_KEY, 0,
                             winreg.KEY_SET_VALUE) as key:
        if enabled:
            interpreter, script = windowed_launch(launcher)
            command = subprocess.list2cmdline([str(interpreter), str(script), "--background"])
            winreg.SetValueEx(key, "Keyshift", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "Keyshift")
            except FileNotFoundError:
                pass
