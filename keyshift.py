"""Application entry point."""
from pathlib import Path
import sys


def main():
    if sys.platform != "win32":
        print("Keyshift is available on Windows only.")
        return 1
    from keyshift.ui import run
    return run(Path(__file__).resolve(), "--background" in sys.argv[1:])


if __name__ == "__main__":
    raise SystemExit(main())
