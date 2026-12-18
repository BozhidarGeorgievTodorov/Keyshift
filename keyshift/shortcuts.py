"""Explicit desktop shortcuts using Windows Shell Link (no external tools)."""
from __future__ import annotations

import ctypes as c
from pathlib import Path
import subprocess
import sys
from uuid import UUID


def windowed_launch(launcher: Path, interpreter: Path | None = None) -> tuple[Path, Path]:
    """Resolve the console-free interpreter and the desktop entry point."""
    interpreter = (interpreter or Path(sys.executable)).with_name("pythonw.exe")
    if not interpreter.is_file():
        raise OSError("pythonw.exe is not available in this Python installation.")
    script = launcher.resolve().with_name("Keyshift.pyw")
    if not script.is_file():
        raise OSError("Keyshift.pyw is missing. Keep the project files together.")
    return interpreter.resolve(), script


class GUID(c.Structure):
    _fields_ = [("data1", c.c_uint32), ("data2", c.c_uint16),
                ("data3", c.c_uint16), ("data4", c.c_ubyte * 8)]

    @classmethod
    def parse(cls, value: str):
        return cls.from_buffer_copy(UUID(value).bytes_le)


HRESULT = c.c_int32
PTR = c.c_void_p


def check(result: int, operation: str) -> None:
    if result < 0:
        raise OSError(f"{operation} failed (0x{result & 0xFFFFFFFF:08X}).")


def method(obj, index, result, *parameters):
    """Bind a COM interface's documented virtual-table method."""
    vtable = c.cast(obj, c.POINTER(c.POINTER(PTR))).contents
    return c.WINFUNCTYPE(result, PTR, *parameters)(vtable[index])


def create_shortcut(destination: Path, launcher: Path) -> None:
    """Create a .lnk to pythonw.exe with the script path as its argument."""
    interpreter, script = windowed_launch(launcher)
    if not destination.parent.is_dir():
        raise OSError("The desktop folder is not available.")
    icon = script.parent / "assets" / "keyshift.ico"

    ole = c.WinDLL("ole32")
    ole.CoInitializeEx.argtypes = [PTR, c.c_uint32]
    ole.CoInitializeEx.restype = HRESULT
    ole.CoUninitialize.argtypes = []
    ole.CoUninitialize.restype = None
    ole.CoCreateInstance.argtypes = [c.POINTER(GUID), PTR, c.c_uint32,
                                     c.POINTER(GUID), c.POINTER(PTR)]
    ole.CoCreateInstance.restype = HRESULT

    hr = ole.CoInitializeEx(None, 2)  # STA. Qt may already have initialized COM.
    owns_init = hr >= 0
    if not owns_init and (hr & 0xFFFFFFFF) != 0x80010106:  # Existing MTA is usable.
        check(hr, "Initialize COM")
    link, persist = PTR(), PTR()
    try:
        clsid = GUID.parse("00021401-0000-0000-C000-000000000046")
        iid_link = GUID.parse("000214F9-0000-0000-C000-000000000046")
        check(ole.CoCreateInstance(c.byref(clsid), None, 1, c.byref(iid_link),
                                   c.byref(link)), "Create Shell Link")
        # IShellLinkW: SetPath, SetArguments, SetWorkingDirectory, SetDescription.
        for index, value, label in (
            (20, str(interpreter), "Set target"),
            (11, subprocess.list2cmdline([str(script)]), "Set arguments"),
            (9, str(script.parent), "Set working directory"),
            (7, "Keyshift - Windows keyboard remapper", "Set description"),
        ):
            check(method(link, index, HRESULT, c.c_wchar_p)(link, value), label)
        if icon.is_file():
            check(method(link, 17, HRESULT, c.c_wchar_p, c.c_int)(link, str(icon), 0),
                  "Set icon")
        # Query IPersistFile and save the ordinary Windows shortcut.
        iid_persist = GUID.parse("0000010B-0000-0000-C000-000000000046")
        check(method(link, 0, HRESULT, c.POINTER(GUID), c.POINTER(PTR))(
            link, c.byref(iid_persist), c.byref(persist)), "Query IPersistFile")
        check(method(persist, 6, HRESULT, c.c_wchar_p, c.c_int32)(
            persist, str(destination.absolute()), 1), "Save shortcut")
    finally:
        if persist.value:
            method(persist, 2, c.c_uint32)(persist)
        if link.value:
            method(link, 2, c.c_uint32)(link)
        if owns_init:
            ole.CoUninitialize()
