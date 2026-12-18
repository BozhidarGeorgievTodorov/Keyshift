# Keyshift

A small desktop utility for remapping individual physical keys on Windows. Select the original and replacement keys by pressing them. Mappings apply system-wide while Keyshift is running.

![Keyshift interface with example mappings](docs/preview.png)

## Features

- Add or remove one-to-one mappings without typing key names.
- Distinguish the numeric keypad from navigation keys, as well as left and right modifiers.
- Enable or pause all mappings with one switch; settings are saved locally.
- Minimize normally to the taskbar; choose whether closing the window exits or keeps Keyshift running in the system tray.
- Reopen an existing instance with the launcher or tray icon; no second keyboard hook is installed.
- Double-click launcher and a desktop shortcut option, with no console required.
- Optional **Start with Windows**, disabled by default on a fresh installation.

Keyshift does not record typing, store keyboard history, transmit data, or depend on a server. It stores only the mappings deliberately selected by the user and application preferences. A user-local IPC endpoint can only request that the existing window be shown.

## Requirements

- Windows 10 or 11, 64-bit recommended.
- Python 3.10 or later (64-bit recommended).
- PySide6 Essentials. No other external dependency is required.

## Run from source

Download and extract the repository into a permanent folder. With Python installed, run the dependency installation once from that folder (skip it if already installed):

```cmd
python -m pip install --user -r requirements.txt
```

Then use **Keyshift.pyw**: double-click it in File Explorer. Windows should use the windowed Python launcher; if asked to choose an application, select `pythonw.exe` from your Python installation. No terminal is needed during normal use.

Open **Settings** and click **Create desktop shortcut** to create `Keyshift.lnk` on your Desktop. The shortcut launches the app through `pythonw.exe` and uses the Keyshift icon. Minimize normally to the taskbar. By default, closing the window exits Keyshift; select **Keep running in the system tray** in Settings if you prefer background operation. **Exit Keyshift** in Settings and **Exit** in the tray always stop the program and restore the keyboard. The original `keyshift.py` entry point remains available for console-based debugging.

The first launch starts with an empty mapping list. For the original Decimal Switch behavior:

1. Click **Add mapping**.
2. Select **Original key**, then press and release the decimal key on your numeric keypad.
3. Select **Replacement key**, then press and release the ordinary period key.
4. Click **Add mapping**. Leave **Enabled** on.

Pressing the numpad decimal now sends the ordinary period key. Its character still depends on the active keyboard layout and modifiers, and applications can apply their own input formatting.

## Settings and startup

[View the Settings dialog](docs/settings.png).

Mappings are stored as JSON at `%APPDATA%\Keyshift\settings.json`. Keyshift starts enabled with no mappings; the startup option is separate and is not enabled automatically. Both startup and close behavior are available under the **Settings** button. Selecting **Start with Windows** creates a current-user startup entry pointing at `Keyshift.pyw` and `pythonw.exe`. Uncheck it before moving or deleting the project folder, and recreate the desktop shortcut after moving the folder. Use the utility only in environments that allow it.

## Development and testing

```cmd
python -m unittest discover -s tests -v
```

The tests exercise the mapping state machine, extended-key distinctions, repeat and release handling, settings, native structure sizes, and the GUI with a fake keyboard engine. The preview above was rendered from the Qt interface using example mappings.

This is an initial development version (0.1.2). The native keyboard hook, tray, desktop shortcut, startup registration, and reopening through the launcher still need a real Windows end-to-end test. Before normal use, verify that the numpad decimal is distinct from Delete, key repeat works, pausing and exiting restore the keyboard, and the tray can reopen the window.

The engine remaps physical keys, not characters or shortcuts. Some unusual hardware keys (including Pause and Print Screen) are not supported. Secure system shortcuts and elevated applications are subject to Windows restrictions. Simultaneously holding an original physical target key and a key mapped to the same target may have ambiguous key-release behavior. This version does not implement profiles, macros, combinations, or automatic application-specific mappings.

## License

MIT. See [LICENSE](LICENSE).
