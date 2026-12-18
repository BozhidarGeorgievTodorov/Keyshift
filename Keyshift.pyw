"""Windows desktop entry point: double-click to run without a console."""
from pathlib import Path
import sys


def main():
    if sys.platform != "win32":
        return 1
    try:
        from keyshift.ui import run
        return run(Path(__file__).resolve(), "--background" in sys.argv[1:])
    except Exception as error:
        # pythonw has no usable console. Show launch errors in a native dialog,
        # including dependency errors that occur before Qt can be imported.
        import ctypes
        message = f"Keyshift could not start.\n\n{type(error).__name__}: {error}"
        if isinstance(error, ModuleNotFoundError) and (error.name or "").startswith("PySide6"):
            message += "\n\nInstall the dependencies from requirements.txt first."
        show_error = ctypes.windll.user32.MessageBoxW
        show_error.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p,
                               ctypes.c_wchar_p, ctypes.c_uint]
        show_error.restype = ctypes.c_int
        show_error(None, message, "Keyshift", 0x10)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
