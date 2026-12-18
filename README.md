# Keyshift

A small desktop utility for remapping individual physical keys on Windows. Select the original and replacement keys by pressing them. Mappings apply system-wide while Keyshift is running.

![Keyshift interface with example mappings](docs/preview.png)

## Features

- Add or remove one-to-one mappings without typing key names.
- Distinguish the numeric keypad from navigation keys, as well as left and right modifiers.
- Enable or pause all mappings with one switch; settings are saved locally.
- Close or minimize to the system tray; use **Exit** to stop the application and release the hook.
- Optional **Start with Windows**, disabled by default on a fresh installation.

Keyshift does not record typing, store keyboard history, transmit data, or depend on a server. It stores only the mappings deliberately selected by the user and the enabled state.

## Requirements

- Windows 10 or 11, 64-bit recommended.
- Python 3.10 or later (64-bit recommended).
- PySide6 Essentials. No other external dependency is required.

## Run from source

Download or clone this repository, then open a command prompt in its directory:

```cmd
python -m pip install --user -r requirements.txt
python keyshift.py
```

To run without a console after testing:

```cmd
pythonw keyshift.py
```

The first launch starts with an empty mapping list. For the original Decimal Switch behavior:

1. Click **Add mapping**.
2. Select **Original key**, then press and release the decimal key on your numeric keypad.
3. Select **Replacement key**, then press and release the ordinary period key.
4. Click **Add mapping**. Leave **Enabled** on.

Pressing the numpad decimal now sends the ordinary period key. Its character still depends on the active keyboard layout and modifiers, and applications can apply their own input formatting.

## Settings and startup

Mappings are stored as JSON at `%APPDATA%\Keyshift\settings.json`. Keyshift starts enabled with no mappings; the startup option is separate and is not enabled automatically. Selecting **Start with Windows** creates a current-user startup entry pointing at this script and `pythonw.exe`. Uncheck it before moving or deleting the project folder. Use the utility only in environments that allow it.

## Development and testing

```cmd
python -m unittest discover -s tests -v
```

The tests exercise the mapping state machine, extended-key distinctions, repeat and release handling, settings, native structure sizes, and the GUI with a fake keyboard engine. The preview above was rendered from the Qt interface using example mappings.

This is an initial development version (0.1.0). The native keyboard hook, tray and startup registration still need a real Windows end-to-end test. Before normal use, verify that the numpad decimal is distinct from Delete, key repeat works, pausing and exiting restore the keyboard, and the tray can reopen the window.

The engine remaps physical keys, not characters or shortcuts. Some unusual hardware keys (including Pause and Print Screen) are not supported. Secure system shortcuts and elevated applications are subject to Windows restrictions. Simultaneously holding an original physical target key and a key mapped to the same target may have ambiguous key-release behavior. This version does not implement profiles, macros, combinations, or automatic application-specific mappings.

## License

MIT. See [LICENSE](LICENSE).
