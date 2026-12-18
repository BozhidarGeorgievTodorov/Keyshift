# Keyshift

**Change what a key on your keyboard does, without programming.**

Keyshift is a small Windows application. For example, if the decimal key on your numeric keypad types a comma, you can make it behave like the regular period key instead. You can also remap other individual keys or combinations using Ctrl, Alt and Shift.

![Keyshift main window with example mappings](docs/preview.png)

[**Leer la guía en español**](README.es.md)

## Contents

- [Installation — first time only](#1-installation--first-time-only)
- [Open Keyshift without a terminal](#2-open-keyshift-without-a-terminal)
- [Change a key](#3-change-a-key)
- [Pause, remove or change a mapping](#4-pause-remove-or-change-a-mapping)
- [Closing, minimizing and settings](#5-closing-minimizing-and-settings)
- [Update, move or uninstall](#6-update-move-or-uninstall)
- [Troubleshooting](#7-troubleshooting)
- [Privacy, limitations and development](#8-privacy-limitations-and-development)

## 1. Installation — first time only

You need Windows 10 or 11, Python 3.10 or later (64-bit recommended), and an additional Python package called PySide6 Essentials. You do **not** need Visual Studio Code, Git, a GitHub account to run the extracted files, or any programming experience. This version does not include a standalone Keyshift installer or executable.

### Step 1 — Install Python

If Python is already installed on your computer, check it first:

1. Press the **Windows key** on your keyboard.
2. Type `cmd`.
3. Click **Command Prompt**. A window with a text prompt opens.
4. Type or paste the following command and press **Enter**:

   ```cmd
   python --version
   ```

5. If you see something like `Python 3.13.5`, Python is installed. If the version is 3.10 or higher, go to Step 2.

If Python is not installed:

- **Microsoft Store or company software store:** open the Start menu, search for your software store, search for Python, select the supported 64-bit Python installation (version 3.12 or 3.13 is a good starting point) and click **Install**. Wait for installation to finish.
- **Personal computer:** you can also download Python from the [official Python website](https://www.python.org/downloads/windows/). If using the traditional Windows installer, check **Add python.exe to PATH** on the first screen, then click **Install Now**. If using the Python Install Manager, follow its installation prompts and install/select a suitable Python version.

Close Command Prompt, reopen it and run `python --version` again. If you installed the Python launcher instead and only `py --version` works, see [Troubleshooting](#7-troubleshooting). Keep to software approved for your computer.

### Step 2 — Download Keyshift

1. Open the [Keyshift repository](https://github.com/BozhidarGeorgievTodorov/Keyshift).
2. Click the green **Code** button.
3. Click **Download ZIP**.
4. Open **File Explorer** (press **Windows + E**) and select **Downloads** on the left.
5. Right-click the downloaded ZIP file (usually `Keyshift-main.zip`) and select **Extract All...**.
6. In the extraction window, choose a permanent location, such as **Documents**, and click **Extract**. The resulting folder is usually called `Keyshift-main`. You may rename it to `Keyshift` now, before creating any shortcuts.
7. Open the extracted folder until you can see these files and folders together:

   ```text
   Keyshift/
   ├── Keyshift.pyw
   ├── keyshift.py
   ├── requirements.txt
   ├── keyshift/
   ├── assets/
   └── ...
   ```

   If the folder contains another folder named `Keyshift-main`, open that inner folder.

If the repository is private, you will need access to download the ZIP from GitHub. Alternatively, the person sharing Keyshift can give you the complete ZIP through an approved method. Do not copy only `Keyshift.pyw`: the other files are required.

**Important:** do not run Keyshift from inside the ZIP. Keep the extracted folder in the same location once you create a shortcut or enable automatic startup.

### Step 3 — Install the required package

You only need to do this once for the Python installation you will use.

1. In File Explorer, open the extracted Keyshift folder that contains `requirements.txt`.
2. Click the **address bar** at the top of File Explorer (where the folder location is displayed, not the search box).
3. Delete its contents, type `cmd` and press **Enter**. A Command Prompt opens in exactly that folder. You do not need to navigate anywhere by typing folder paths.
4. Copy the following command, paste it into Command Prompt (Ctrl + V) and press **Enter**:

   ```cmd
   python -m pip install --user -r requirements.txt
   ```

5. Wait until the command finishes and the prompt returns. A message such as `Successfully installed ...` or `Requirement already satisfied` is normal. If you see an error, refer to [Troubleshooting](#7-troubleshooting).
6. Confirm that the package is installed by typing:

   ```cmd
   python -c "import PySide6; print(PySide6.__version__)"
   ```

   A version number means the package can be loaded. Close Command Prompt by clicking its **X**.

That's the initial setup. Normally, you will not need Command Prompt again.

## 2. Open Keyshift without a terminal

### First launch

1. Go back to your Keyshift folder in File Explorer.
2. Find **`Keyshift.pyw`** (not `keyshift.py`).

   If Windows hides file extensions, show them first:
   - **Windows 11:** **View > Show > File name extensions**.
   - **Windows 10:** the **View** tab > tick **File name extensions**.

3. Double-click `Keyshift.pyw`. If the Keyshift window appears, skip to **Create a desktop shortcut** below.

### If Windows asks which application should open the file

The `.pyw` file needs the windowed Python interpreter, called **`pythonw.exe`**, so it opens without a black console window. Do not select Notepad, Visual Studio Code or `python.exe`.

First, find the actual location on your computer:

1. Open Command Prompt: press the Windows key, type `cmd` and press Enter.
2. Paste this command and press Enter:

   ```cmd
   python -c "from pathlib import Path; import sys; print(Path(sys.executable).with_name('pythonw.exe'))"
   ```

3. The command displays a complete path. For example, if Python 3.13 was installed with the traditional installer for the current user, it might look like this:

   ```text
   C:\Users\YourName\AppData\Local\Programs\Python\Python313\pythonw.exe
   ```

   The username and Python version will be different on your computer. Copy **your own command's output**, not the example. For a traditional installation you can also open the parent folder by pressing **Windows + R**, entering `%LOCALAPPDATA%\Programs\Python`, and opening the appropriate `Python313`, `Python312`, or other version folder. AppData is normally hidden, but entering the path opens it directly.

4. In File Explorer, right-click `Keyshift.pyw` and choose **Open with > Choose another app**. (If double-clicking already opened the application selection window, use it.)
5. Select **Choose an app on your PC** (on some Windows versions: **More apps > Look for another app on this PC**).
6. In the file selection window, paste the complete path copied in Step 3 into the **File name** box at the bottom, then click **Open**.
7. If offered, select **Always** or tick **Always use this app to open .pyw files** to remember the choice. This changes the default application for all `.pyw` files, not just Keyshift. You can choose **Just once** instead.
8. Keyshift should open. If it does not, double-click `Keyshift.pyw` again.

**Microsoft Store / managed Python:** the actual location may be inside a protected WindowsApps folder, so the file selection window may not let you browse to it. Do not change folder permissions. Instead, open Command Prompt in the Keyshift folder as described in Step 3 of installation and try:

```cmd
pythonw Keyshift.pyw
```

If `pythonw` is not recognized or Keyshift cannot be launched, use the troubleshooting section. The Windows application association may also be adjustable through **Settings > Apps > Default apps**, searching for `.pyw`. See [Microsoft's guide to default apps](https://support.microsoft.com/en-us/windows/apps/change-default-apps-in-windows) and [Python's Windows documentation](https://docs.python.org/3/using/windows.html).

### Create a desktop shortcut (recommended)

After the Keyshift window has opened:

1. Click **Settings** (the gear button, top right).
2. Click **Create desktop shortcut**.
3. If Keyshift asks whether to replace an existing shortcut, click **Yes** only if you want to replace it.
4. When you see the confirmation, click **Done**.
5. Go to your desktop. You should see a shortcut called **Keyshift** with its green icon.
6. From now on, double-click that desktop shortcut whenever you want to open Keyshift.

You do not need to use Command Prompt, open the project folder or select the Python application each time. Do not move the project folder after creating the shortcut.

## 3. Change a key

A mapping consists of two keys: the **original key** you physically press, and the **replacement key** you want the computer to receive.

### Example: make the numeric keypad decimal key type a period

1. Open Keyshift.
2. Click **+ Add mapping**.
3. Under **Original key**, click **Click to select a key**.
4. Press and release the decimal key on the **numeric keypad** (usually next to the 0 key). Keep Num Lock on for this example. The button should now display **Numpad Decimal**.
5. Under **Replacement key**, click **Click to select a key**.
6. Press and release the ordinary period key on the main keyboard, usually next to the comma key. Do not press the numeric keypad decimal key again. The button should display a period (`.`).
7. Click **Add mapping**.

   ![Add mapping dialog showing numeric keypad decimal mapped to the ordinary period key](docs/add-mapping.png)

8. In the main window, check that the new mapping appears and that the top-right button says **Enabled** (green). If it says **Paused**, click it.
9. Open Notepad from the Windows Start menu and press the numeric keypad decimal key. It should behave like the ordinary period key. Then try it in the application where you need it.

The replacement is the physical key, not guaranteed literal text: the active keyboard language, Shift and the receiving application (including Excel's number/date formatting) can still affect the displayed result.

### Example: swap the hyphen and underscore

1. Remove any previous mapping you created for this experiment, particularly one mentioning **Key 36 E0** or **Right Shift**.
2. Click **+ Add mapping**.
3. For **Original key**, click its field and press and release the ordinary hyphen key (`-`).
4. For **Replacement key**, click its field, hold either Shift key, press the hyphen key and release **both** keys. You should see **Shift + -** (the exact base-key name depends on your keyboard layout).
5. Click **Add mapping**. If Enabled, pressing the hyphen key now produces the shifted hyphen on layouts where that is the underscore.
6. To change the underscore back to a hyphen, create a second mapping: **Original key = Shift + -**, **Replacement key = -**.
7. Test both in Notepad. With both rules enabled, the usual hyphen and underscore should be exchanged.

   ![Add mapping dialog showing a hyphen mapped to Shift plus hyphen](docs/add-combination.png)

Either Shift works for a combination. When captured on its own, each Shift remains distinct (**Left Shift** or **Right Shift**).

### Example: turn F2 into Copy

Select F2 as **Original key**. In the **Replacement key** field, hold Ctrl, press C, then release both keys. Click **Add mapping**. Select some text in Notepad and press F2 to test the Ctrl+C shortcut. You can similarly assign F3 to Ctrl+V.

You can hold more than one modifier, such as Ctrl+Shift+S; press the modifiers first, then the regular key, and release all keys. For a modifier on its own, press and release only that modifier. A combination requires one regular key: multiple modifiers on their own or a sequence of different regular keys are not supported.

When a specific combination and a standalone key both have mappings, the exact combination takes priority. If no exact combination exists, the regular key's mapping is used if one exists. Left and right Ctrl, Alt and Shift are interchangeable in combinations but distinct when selected individually. For simple-to-simple mappings, held modifiers are preserved; mappings involving a combination emit a complete press and release with the destination modifiers, including on key repeat. They are intended for characters and shortcuts, not for holding a destination chord continuously.

To remap a different key, follow the same steps using the two keys you want. Mappings apply across your Windows session while Keyshift is enabled, not just in one application. The original replacement key also remains usable normally.

## 4. Pause, remove or change a mapping

| What you want to do | How to do it |
| --- | --- |
| Temporarily restore normal keyboard behavior | Click **Enabled**. It changes to **Paused**. |
| Reactivate all saved mappings | Click **Paused**. It changes to **Enabled**. |
| Delete one mapping | Click its row in the table, then click **Remove**. |
| Change an existing mapping | Remove the old mapping and create a new one with **+ Add mapping**. |
| Add another mapping | Click **+ Add mapping** again. |

Mappings and the enabled/paused state are saved automatically. You do not have to recreate them every time you open Keyshift.

## 5. Closing, minimizing and settings

![Keyshift Settings window showing startup checked and exit on close](docs/settings.png)

The screenshot uses example settings; startup remains off by default. The square checkbox enables or disables startup; choose one of the circular options for closing behavior.

Click **Settings** in the top-right corner of the main window.

- **Start with Windows:** tick this box to run Keyshift automatically when you sign in to Windows. It starts in the background if the system tray is available, using your saved enabled/paused state. Untick it to stop automatic startup. It is off by default.
- **When closing the window > Exit Keyshift:** the default option. Clicking the main window's **X** stops the program and returns the keyboard to normal.
- **When closing the window > Keep running in the system tray:** clicking the main window's **X** hides the window but keeps Keyshift running. Enabled mappings remain active. This option is unavailable if Windows does not provide a system tray.
- **Create desktop shortcut:** creates or replaces the desktop shortcut, with your confirmation if it already exists.
- **Exit Keyshift** (the red button at the bottom): always stops the entire program, regardless of your closing preference. Your saved mappings are preserved.
- **Done:** closes Settings and returns to the main window. Changes are saved as you make them.

Minimizing using the **–** button always keeps Keyshift in the taskbar and leaves its mappings active if enabled. Click its taskbar button to restore the window.

### Where is Keyshift if the window disappears?

Look near the clock in the bottom-right corner of the Windows taskbar (the system tray or notification area).

1. If its green icon is not visible, click the small up-arrow **^** to show hidden icons. The icon is grey when Keyshift is paused.
2. Click the Keyshift icon to reopen the window, or right-click it and select **Open Keyshift**.
3. The right-click menu also has **Settings**, **Enabled** (toggle mappings) and **Exit** (stop Keyshift completely).

You can also open the desktop shortcut or `Keyshift.pyw` again. Keyshift tries to show the existing window instead of starting another copy. If it reports that Keyshift is already running, use the tray or taskbar.

## 6. Update, move or uninstall

### Update to a newer version

1. Completely close Keyshift using **Settings > Exit Keyshift** or the tray's **Exit** option.
2. Download and extract the newer ZIP to a temporary folder.
3. Copy the contents of the new extracted folder into your original permanent Keyshift folder; choose **Replace the files in the destination** when asked.
4. If the new version has changed `requirements.txt`, repeat Step 3 of the installation guide.
5. Open Keyshift using your existing desktop shortcut or `Keyshift.pyw`.

Your mappings are in a separate settings file, so replacing the project files does not normally delete them. Version 0.2.0 reads older settings, including the old Right Shift identifier. After saving settings in 0.2.0, older versions cannot read the new combination-capable format. Back up `%APPDATA%\Keyshift\settings.json` before updating if you may want to roll back.

### Move the folder

Untick **Start with Windows** in Settings first, then exit Keyshift. Move the entire folder, open `Keyshift.pyw` from its new location, create the desktop shortcut again, and re-enable startup if desired. Old shortcuts and startup entries point to the old location.

### Uninstall Keyshift

1. Open Settings and untick **Start with Windows**.
2. Click the red **Exit Keyshift** button.
3. Delete the Keyshift folder and its desktop shortcut.

If you also want to delete your saved preferences, press **Windows + R**, type `%APPDATA%\Keyshift`, press Enter, and delete the `settings.json` file (or the entire Keyshift settings folder). Do this only after exiting the application. This removes your saved mappings. You do not need to uninstall Python or its packages; they may be used by other programs.

## 7. Troubleshooting

| Problem | What to do |
| --- | --- |
| `python` is not recognized or opens the Store | Install Python using Step 1 and reopen Command Prompt. Try `py --version`. If only `py` works, use `py` instead of `python` in the installation, verification and path commands. |
| `requirements.txt` not found | The Command Prompt is in the wrong folder. Close it and open `cmd` from File Explorer's address bar in the folder containing `requirements.txt`. |
| `No module named PySide6` | Repeat installation Step 3. Confirm that the Python interpreter opening Keyshift is the same installation you used to install PySide6. |
| `pip` is missing, download fails or installation is denied | Confirm Python was installed correctly and that package installation is permitted on your network/device. On a managed computer, ask the relevant support team if it remains blocked. |
| Double-click opens a text editor, a black window or the application chooser | Open `Keyshift.pyw` with `pythonw.exe` as explained in Step 2 or use the Keyshift desktop shortcut once it is created. |
| Nothing opens | Look in the tray and taskbar first; the app may already be running. If not, open Command Prompt in the Keyshift folder and run `python keyshift.py` (this diagnostic launch intentionally keeps a console so errors are visible). |
| Can't create a desktop shortcut or enable startup | Keyshift displays an error in Settings. Check that the full extracted folder exists and that the Python installation has an accessible `pythonw.exe`. You can still open the app manually if supported. |
| A key will not select | Click the key field, press a key or hold the desired modifiers, press the regular key, and release all keys within 10 seconds. Keep the dialog in focus. Click the field again if capture was cancelled. |
| A mapping will not save | Do not use the identical source and replacement or add a source key/combination that already has a mapping. Remove its existing mapping first. |
| The key still types the original character | Verify **Enabled**, confirm the mapping direction in the table, test in Notepad, and check Num Lock and the keyboard language. If only one application behaves differently, it may apply its own formatting or input restrictions. |
| You need your normal keyboard back immediately | Click **Paused**, or choose **Exit** from the tray. If the application does not respond, use the mouse to open **Task Manager** (right-click the taskbar), identify the Keyshift/Python process belonging to Keyshift and end it. Do not stop unrelated Python processes. |
| Windows or company software blocks the application | Do not change security settings or folder permissions to force it to run. Use the supported installation method or consult your administrator. |

## 8. Privacy, limitations and development

Keyshift does not record typing, store keyboard history, or send data anywhere. It saves intentionally selected mappings and preferences locally at `%APPDATA%\Keyshift\settings.json`. Its local inter-process connection only requests that an existing Keyshift window be displayed.

Keyshift v0.2.1 remaps individual physical keys and single-key combinations with Ctrl, Alt and Shift, not literal text, sequences or macros. The Windows key and AltGr are not supported as independent combination modifiers; the behavior of Alt/AltGr and system shortcuts depends on Windows and the active layout. It has no application-specific profiles. Some unusual hardware keys, including Pause and Print Screen, are not supported. Secure Windows shortcuts and elevated applications are subject to Windows restrictions. Holding a physical replacement key and a remapped key simultaneously can cause ambiguous release behavior.

This is an early development version. GUI and logic have been tested using simulated input; native keyboard handling (including shortcut injection and Right Shift on different hardware), shortcuts, startup registration, tray and reopening must still be checked in real Windows end-to-end testing. Before relying on it, test a mapping in Notepad, pause it, resume it and exit to verify that ordinary keyboard behavior returns. The images show the actual Qt interface with example mappings, rendered for documentation.

For developers:

```cmd
python -m unittest discover -s tests -v
```

The tests cover mapping state, physical key distinctions, repeated presses and releases, saved settings, native structure sizes, and the GUI using a fake engine.

## License

MIT. See [LICENSE](LICENSE).
