"""Windows keyboard and startup integration. No keyboard events are recorded."""
from __future__ import annotations

import ctypes as c
from ctypes import wintypes as w
from pathlib import Path
import subprocess
import sys

from .model import Key, Mapping, RemapState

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
        self.capture_key = None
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

    def _ensure_hook(self):
        if not self.hook:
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
        elif self.capture_window is None:
            self._remove_hook()

    def begin_capture(self, window: int):
        self.capture_window = window
        self.capture_key = None
        self.captured = None
        try:
            self._ensure_hook()
        except Exception:
            self.capture_window = None
            raise

    def end_capture(self):
        self.capture_window = self.capture_key = self.captured = None
        if not self.state.rules:
            self._remove_hook()

    def take_capture(self):
        key = self.captured
        self.captured = None
        return key

    def take_error(self):
        error = self.error
        self.error = None
        if self.state.failed:
            self.state.failed = False
            return error or "Windows did not accept a replacement key."
        return error

    def close(self):
        self.capture_window = self.capture_key = self.captured = None
        try:
            self.configure([])
        finally:
            self._remove_hook()

    def _emit(self, key: Key, down: bool) -> bool:
        flags = 0x0008 | (0x0001 if key.extended else 0) | (0 if down else 0x0002)
        value = Input()
        value.type = 1  # INPUT_KEYBOARD
        value.data.ki = KeyInput(0, key.scan, flags, 0, 0)
        return self.send(1, c.byref(value), c.sizeof(Input)) == 1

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
                    scan = int(event.scanCode)
                    extended = bool(event.flags & 0x01)
                    identity = (scan, extended)
                    down = message in (0x100, 0x104)
                    if self.capture_window is not None:
                        if self.capture_key is not None and identity == self.capture_key.identity:
                            if not down:
                                self.captured = self.capture_key
                                self.capture_key = None
                                self.capture_window = None
                            return 1
                        if (down and self.capture_key is None and self.captured is None
                                and self.foreground() == self.capture_window
                                and 1 <= scan <= 255 and event.vkCode not in (0x13, 0x2C, 0xE5, 0xE7)):
                            self.capture_key = Key(scan, extended, self._label(scan, extended))
                            return 1
                    elif self.state.event(identity, down, self._emit):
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
            interpreter = Path(sys.executable).with_name("pythonw.exe")
            if not interpreter.exists():
                raise OSError("pythonw.exe is not available in this Python installation.")
            command = subprocess.list2cmdline([str(interpreter), str(launcher.resolve()), "--background"])
            winreg.SetValueEx(key, "Keyshift", 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, "Keyshift")
            except FileNotFoundError:
                pass
