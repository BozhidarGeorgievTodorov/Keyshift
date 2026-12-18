"""Small Qt interface for configuring and controlling physical key mappings."""
from __future__ import annotations

import os
from pathlib import Path
import sys
import signal
import time

from PySide6.QtCore import Qt, QTimer, QStandardPaths
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QFrame, QHBoxLayout,
    QHeaderView, QLabel, QMainWindow, QMenu, QMessageBox, QPushButton,
    QStackedWidget, QSystemTrayIcon, QTableWidget, QTableWidgetItem, QVBoxLayout,
    QWidget, QAbstractItemView, QRadioButton, QButtonGroup,
)

from .model import Key, Mapping, Settings, load_settings, save_settings, validate_mappings
from .windows import Engine, SingleInstance, startup_enabled, set_startup
from .shortcuts import create_shortcut
from .instance import InstanceEndpoint, endpoint_name, request_show

STYLE = """
QWidget { background: #17191c; color: #e9ebee; font-family: 'Segoe UI'; font-size: 13px; }
QLabel#heading { font-size: 26px; font-weight: 650; color: #f5f6f7; }
QLabel#secondary { color: #a4a9b0; }
QLabel#section { font-size: 15px; font-weight: 600; }
QLabel#status { color: #a4a9b0; font-size: 12px; }
QPushButton { background: #2a2e33; border: 1px solid #3a4047; border-radius: 7px;
              padding: 8px 14px; min-height: 22px; font-weight: 500; }
QPushButton:hover { background: #353a40; }
QPushButton:pressed { background: #41474e; }
QPushButton:disabled { background: #222529; color: #666d76; border-color: #292e34; }
QPushButton#primary, QPushButton#toggle:checked { background: #9de2b9; color: #10251a;
    border: 1px solid #9de2b9; font-weight: 650; }
QPushButton#primary:hover, QPushButton#toggle:checked:hover { background: #b4ebc9; }
QPushButton#primary:disabled { background: #2b3a31; color: #7d9989; border-color: #38493e; }
QPushButton#capture { text-align: left; padding: 12px; min-height: 24px; }
QPushButton#exit { color: #ffb6b6; background: #35282a; border-color: #583b40; }
QPushButton#exit:hover { background: #4a3035; }
QRadioButton { spacing: 9px; }
QRadioButton::indicator { width: 15px; height: 15px; border: 1px solid #737b85;
                          border-radius: 8px; background: #22262a; }
QRadioButton::indicator:checked { background: #9de2b9; border: 4px solid #3b5747; }
QRadioButton:disabled { color: #737b85; }
QFrame#panel { background: #1d2024; border: 1px solid #30343a; border-radius: 9px; }
QTableWidget { background: #1d2024; alternate-background-color: #21252a; border: 0;
    gridline-color: #30343a; selection-background-color: #354b40; selection-color: #f4fbf7; }
QTableWidget::item { padding: 9px 10px; outline: 0; }
QHeaderView::section { background: #24282d; color: #aeb4bb; padding: 9px 10px;
    border: 0; border-bottom: 1px solid #34383e; font-weight: 600; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 15px; height: 15px; border: 1px solid #737b85;
                       border-radius: 4px; background: #22262a; }
QCheckBox::indicator:checked { background: #9de2b9; border: 3px solid #3b5747; }
QMenu { background: #24282d; border: 1px solid #3a4047; padding: 4px; }
QMenu::item { padding: 6px 24px 6px 10px; } QMenu::item:selected { background: #354b40; }
QMenu::separator { height: 1px; background: #41474e; margin: 4px 8px; }
"""


def app_icon(enabled: bool = True) -> QIcon:
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor("#9de2b9" if enabled else "#5c626b"))
    painter.drawRoundedRect(2, 2, 60, 60, 14, 14)
    pen = QPen(QColor("#15291c" if enabled else "#f2f3f5"), 5)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.drawLine(18, 24, 45, 24)
    painter.drawLine(36, 15, 45, 24)
    painter.drawLine(45, 24, 36, 33)
    painter.drawLine(46, 40, 19, 40)
    painter.drawLine(28, 31, 19, 40)
    painter.drawLine(19, 40, 28, 49)
    painter.end()
    return QIcon(pixmap)


def heading(text, object_name):
    label = QLabel(text)
    label.setObjectName(object_name)
    return label


class StatusLabel(QLabel):
    """Keep the footer compact when there is no status to report."""
    def __init__(self):
        super().__init__()
        self.setObjectName("status")
        self.setWordWrap(True)
        self.hide()

    def setText(self, text):
        super().setText(text)
        self.setVisible(bool(text))

    def clear(self):
        self.setText("")


class CaptureDialog(QDialog):
    def __init__(self, engine: Engine, mappings: list[Mapping], parent=None):
        super().__init__(parent)
        self.engine = engine
        self.mappings = mappings
        self.keys: list[Key | None] = [None, None]
        self.selecting: int | None = None
        self.deadline = 0.0
        self.mapping = None
        self.setWindowTitle("Add mapping")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(heading("Add mapping", "section"))
        self.buttons = []
        for index, name in enumerate(("Original key", "Replacement key")):
            layout.addWidget(heading(name, "secondary"))
            button = QPushButton("Click to select a key")
            button.setObjectName("capture")
            button.clicked.connect(lambda checked=False, i=index: self.start_capture(i))
            self.buttons.append(button)
            layout.addWidget(button)
        self.status = heading("Press and release a key, or hold Ctrl, Alt or Shift while pressing another key.", "secondary")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        button_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.add = button_box.addButton("Add mapping", QDialogButtonBox.ButtonRole.AcceptRole)
        self.add.setObjectName("primary")
        self.add.setEnabled(False)
        self.add.clicked.connect(self.accept_mapping)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        self.timer = QTimer(self)
        self.timer.setInterval(30)
        self.timer.timeout.connect(self.poll)

    def start_capture(self, index):
        self.stop_capture()
        self.selecting = index
        self.deadline = time.monotonic() + 10
        try:
            self.engine.begin_capture(int(self.winId()))
        except OSError as error:
            self.selecting = None
            self.status.setText(f"Could not capture key: {error}")
            self.refresh()
            return
        self.status.setText("Press a key or combination, then release all keys. Waiting…")
        self.refresh()
        self.timer.start()

    def stop_capture(self):
        self.timer.stop()
        self.selecting = None
        try:
            self.engine.end_capture()
        except OSError as error:
            self.status.setText(f"Could not release capture: {error}")

    def poll(self):
        key = self.engine.take_capture()
        error = self.engine.take_error()
        if key is not None and self.selecting is not None:
            self.keys[self.selecting] = key
            self.stop_capture()
            self.status.setText("Select the other key or add the mapping.")
        elif error or time.monotonic() > self.deadline or not self.isActiveWindow():
            self.stop_capture()
            self.status.setText(error or "Capture cancelled. Click a key field to try again.")
        self.refresh()

    def refresh(self):
        for i, button in enumerate(self.buttons):
            button.setText("Press a key…" if self.selecting == i else
                           self.keys[i].display if self.keys[i] else "Click to select a key")
        self.add.setEnabled(self.selecting is None and all(self.keys))

    def accept_mapping(self):
        source, target = self.keys
        if source is None or target is None:
            return
        mapping = Mapping(source, target)
        try:
            validate_mappings([*self.mappings, mapping])
        except ValueError as error:
            self.status.setText(str(error))
            return
        self.mapping = mapping
        self.accept()

    def done(self, result):
        self.stop_capture()
        super().done(result)


class SettingsDialog(QDialog):
    """Explicit choices for starting and closing Keyshift."""
    def __init__(self, owner):
        super().__init__(owner)
        self.owner = owner
        self.setWindowTitle("Settings")
        self.setMinimumWidth(420)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(14)
        layout.addWidget(heading("Settings", "heading"))
        self.startup = QCheckBox("Start with Windows")
        try:
            self.startup.setChecked(startup_enabled())
        except OSError:
            self.startup.setEnabled(False)
            self.startup.setToolTip("Startup settings are unavailable.")
        self.startup.toggled.connect(self.change_startup)
        layout.addWidget(self.startup)
        layout.addWidget(heading("When closing the window", "section"))
        self.exit_radio = QRadioButton("Exit Keyshift")
        self.tray_radio = QRadioButton("Keep running in the system tray")
        self.group = QButtonGroup(self)
        self.group.addButton(self.exit_radio)
        self.group.addButton(self.tray_radio)
        has_tray = owner.tray is not None
        self.tray_radio.setEnabled(has_tray)
        self.tray_radio.setChecked(owner.close_to_tray and has_tray)
        self.exit_radio.setChecked(not (owner.close_to_tray and has_tray))
        if not has_tray:
            self.tray_radio.setToolTip("The system tray is unavailable.")
        self.exit_radio.toggled.connect(lambda checked: self.change_close(False) if checked else None)
        self.tray_radio.toggled.connect(lambda checked: self.change_close(True) if checked else None)
        layout.addWidget(self.exit_radio)
        layout.addWidget(self.tray_radio)
        hint = heading("Minimize always keeps Keyshift in the taskbar.", "secondary")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        self.shortcut_button = QPushButton("Create desktop shortcut")
        self.shortcut_button.clicked.connect(self.create_desktop_shortcut)
        layout.addWidget(self.shortcut_button)
        self.notice = StatusLabel()
        layout.addWidget(self.notice)
        row = QHBoxLayout()
        exit_button = QPushButton("Exit Keyshift")
        exit_button.setObjectName("exit")
        exit_button.clicked.connect(self.exit_application)
        row.addWidget(exit_button)
        row.addStretch()
        done = QPushButton("Done")
        done.setObjectName("primary")
        done.clicked.connect(self.accept)
        row.addWidget(done)
        layout.addLayout(row)

    def change_close(self, to_tray):
        self.owner.close_to_tray = to_tray
        self.owner.persist(self.notice)

    def change_startup(self, enabled):
        try:
            set_startup(enabled, self.owner.launcher)
        except OSError as error:
            self.startup.blockSignals(True)
            self.startup.setChecked(not enabled)
            self.startup.blockSignals(False)
            self.notice.setText(f"Startup setting failed: {error}")

    def create_desktop_shortcut(self):
        directory = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DesktopLocation)
        if not directory:
            self.notice.setText("The desktop folder is unavailable.")
            return
        destination = Path(directory) / "Keyshift.lnk"
        if destination.exists():
            reply = QMessageBox.question(self, "Replace desktop shortcut?",
                                         "Keyshift.lnk already exists on your desktop. Replace it?",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                                         QMessageBox.StandardButton.No)
            if reply != QMessageBox.StandardButton.Yes:
                return
        try:
            create_shortcut(destination, self.owner.launcher)
        except OSError as error:
            self.notice.setText(f"Could not create shortcut: {error}")
            return
        self.notice.setText("Desktop shortcut created. Open Keyshift from your desktop.")

    def exit_application(self):
        self.accept()
        self.owner.quit()


class MainWindow(QMainWindow):
    def __init__(self, engine, settings, config_path, launcher, load_error=None):
        super().__init__()
        self.engine = engine
        self.settings = settings
        self.config_path = config_path
        self.launcher = launcher
        self.mappings = list(settings.mappings)
        self.enabled = settings.enabled
        self.close_to_tray = settings.close_to_tray
        self.quitting = False
        self.tray = None
        self.setWindowTitle("Keyshift")
        self.setMinimumSize(550, 385)
        self.resize(690, 460)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(26, 22, 26, 20)
        layout.setSpacing(16)

        header = QHBoxLayout()
        logo = QLabel()
        logo.setPixmap(app_icon().pixmap(45, 45))
        header.addWidget(logo)
        title_layout = QVBoxLayout()
        title_layout.setSpacing(0)
        title_layout.addWidget(heading("Keyshift", "heading"))
        self.summary = heading("", "secondary")
        title_layout.addWidget(self.summary)
        header.addLayout(title_layout, 1)
        self.toggle = QPushButton()
        self.toggle.setObjectName("toggle")
        self.toggle.setCheckable(True)
        self.toggle.setMinimumWidth(112)
        self.toggle.clicked.connect(self.change_enabled)
        header.addWidget(self.toggle)
        self.settings_button = QPushButton("⚙ Settings")
        self.settings_button.setAccessibleName("Settings")
        self.settings_button.clicked.connect(self.open_settings)
        header.addWidget(self.settings_button)
        layout.addLayout(header)

        toolbar = QHBoxLayout()
        toolbar.addWidget(heading("Key mappings", "section"), 1)
        self.remove = QPushButton("Remove")
        self.remove.clicked.connect(self.remove_selected)
        toolbar.addWidget(self.remove)
        add = QPushButton("+ Add mapping")
        add.setObjectName("primary")
        add.clicked.connect(self.add_mapping)
        toolbar.addWidget(add)
        layout.addLayout(toolbar)

        panel = QFrame()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(1, 1, 1, 1)
        self.pages = QStackedWidget()
        panel_layout.addWidget(self.pages)
        empty = QWidget()
        empty_layout = QVBoxLayout(empty)
        empty_layout.addStretch()
        empty_label = heading("No mappings yet", "section")
        empty_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(empty_label)
        hint = heading("Add a mapping to change what a key does.", "secondary")
        hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(hint)
        empty_layout.addStretch()
        self.pages.addWidget(empty)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["Original key", "", "Replacement key"])
        self.table.verticalHeader().hide()
        self.table.verticalHeader().setDefaultSectionSize(46)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Fixed)
        self.table.setColumnWidth(1, 36)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setShowGrid(False)
        self.table.setAlternatingRowColors(True)
        self.table.itemSelectionChanged.connect(self.update_remove)
        self.pages.addWidget(self.table)
        layout.addWidget(panel, 1)

        self.notice = StatusLabel()
        layout.addWidget(self.notice)

        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(self)
            menu = QMenu(self)
            open_action = menu.addAction("Open Keyshift")
            open_action.triggered.connect(self.show_window)
            settings_action = menu.addAction("Settings")
            settings_action.triggered.connect(self.open_settings)
            self.tray_toggle = menu.addAction("Enabled")
            self.tray_toggle.setCheckable(True)
            self.tray_toggle.triggered.connect(self.change_enabled)
            menu.addSeparator()
            menu.addAction("Exit").triggered.connect(self.quit)
            self.tray.setContextMenu(menu)
            self.tray.activated.connect(self.tray_activated)
            self.tray.setIcon(app_icon(self.enabled))
            self.tray.show()
        self.refresh_table()
        self.apply_configuration()
        if load_error:
            self.notice.setText("Settings could not be loaded. Using an empty configuration.")
        self.error_timer = QTimer(self)
        self.error_timer.setInterval(150)
        self.error_timer.timeout.connect(self.poll_error)
        self.error_timer.start()

    def apply_configuration(self):
        try:
            self.engine.configure(self.mappings if self.enabled else [])
        except OSError as error:
            self.enabled = False
            self.notice.setText(f"Remapping unavailable: {error}")
        self.refresh_status()

    def refresh_status(self):
        count = len(self.mappings)
        self.summary.setText(f"{count} {'mapping' if count == 1 else 'mappings'} · " +
                             ("Active" if self.enabled and count else "Ready" if self.enabled else "Paused"))
        self.toggle.setChecked(self.enabled)
        self.toggle.setText("Enabled" if self.enabled else "Paused")
        icon = app_icon(self.enabled)
        self.setWindowIcon(icon)
        if self.tray:
            self.tray.setIcon(icon)
            self.tray.setToolTip(f"Keyshift · {'Enabled' if self.enabled else 'Paused'}")
            self.tray_toggle.setChecked(self.enabled)
        self.update_remove()

    def refresh_table(self):
        self.table.setRowCount(len(self.mappings))
        for row, mapping in enumerate(self.mappings):
            for col, value in enumerate((mapping.source.display, "→", mapping.target.display)):
                item = QTableWidgetItem(value)
                if col == 1:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.table.setItem(row, col, item)
        self.pages.setCurrentIndex(1 if self.mappings else 0)
        self.update_remove()

    def update_remove(self):
        self.remove.setEnabled(self.table.currentRow() >= 0 and bool(self.mappings))

    def persist(self, notice=None):
        try:
            save_settings(self.config_path, Settings(self.enabled, tuple(self.mappings),
                                                     self.close_to_tray))
        except OSError as error:
            (notice if notice is not None else self.notice).setText(f"Could not save settings: {error}")

    def change_enabled(self, enabled):
        self.notice.clear()
        self.enabled = bool(enabled)
        self.apply_configuration()
        self.persist()

    def add_mapping(self):
        self.notice.clear()
        try:
            self.engine.configure([])
        except OSError as error:
            self.notice.setText(f"Could not pause keyboard: {error}")
            return
        self.error_timer.stop()
        if self.tray:
            self.tray_toggle.setEnabled(False)
        try:
            dialog = CaptureDialog(self.engine, self.mappings, self)
            if dialog.exec() == QDialog.DialogCode.Accepted and dialog.mapping:
                self.mappings.append(dialog.mapping)
                self.refresh_table()
        finally:
            self.apply_configuration()
            self.persist()
            if self.tray:
                self.tray_toggle.setEnabled(True)
            self.error_timer.start()

    def remove_selected(self):
        row = self.table.currentRow()
        if 0 <= row < len(self.mappings):
            self.notice.clear()
            self.mappings.pop(row)
            self.refresh_table()
            self.apply_configuration()
            self.persist()

    def poll_error(self):
        error = self.engine.take_error()
        if error:
            was_enabled = self.enabled
            if was_enabled:
                self.enabled = False
                self.apply_configuration()
                self.persist()
            self.notice.setText(error)
            if was_enabled and self.tray and not self.isVisible():
                self.tray.showMessage("Keyshift paused", error)

    def open_settings(self):
        active = QApplication.activeModalWidget()
        if active is not None:
            self.show_window()
            return
        self.show_window()
        dialog = SettingsDialog(self)
        try:
            dialog.exec()
        finally:
            dialog.deleteLater()

    def tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.show_window()

    def show_window(self):
        if self.isMinimized():
            self.setWindowState(self.windowState() & ~Qt.WindowState.WindowMinimized)
        self.show()
        self.raise_()
        self.activateWindow()
        # If settings or capture is already open, bring that dialog forward.
        active = QApplication.activeModalWidget()
        if active is not None:
            active.raise_()
            active.activateWindow()

    def closeEvent(self, event):
        if not self.quitting and self.close_to_tray and self.tray is not None:
            event.ignore()
            self.hide()
        else:
            event.accept()
            if not self.quitting:
                self.quit()

    def quit(self):
        self.quitting = True
        if self.tray:
            self.tray.hide()
        QApplication.instance().quit()


def run(launcher: Path, background: bool) -> int:
    app = QApplication(sys.argv[:1])
    app.setApplicationName("Keyshift")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    app.setWindowIcon(app_icon())
    instance = SingleInstance()
    if not instance.acquired:
        if not background and not request_show(endpoint_name()):
            QMessageBox.information(None, "Keyshift", "Keyshift is already running. Open it from the system tray or taskbar.")
        return 0
    engine = None
    endpoint = None
    try:
        path = Path(os.environ.get("APPDATA", Path.home())) / "Keyshift" / "settings.json"
        error = None
        try:
            settings = load_settings(path)
        except (ValueError, KeyError, TypeError, OSError) as exc:
            settings, error = Settings(False), str(exc)
        engine = Engine()
        window = MainWindow(engine, settings, path, launcher, error)
        app.setQuitOnLastWindowClosed(False)
        try:
            endpoint = InstanceEndpoint(endpoint_name(), window.show_window, app)
        except OSError:
            window.notice.setText("Reopening from the launcher is unavailable. Use the tray or taskbar.")
        if not background or not window.tray or error:
            window.show()
        signal.signal(signal.SIGINT, lambda *_: window.quit())
        return app.exec()
    finally:
        try:
            if endpoint:
                endpoint.close()
        finally:
            try:
                if engine:
                    engine.close()
            finally:
                instance.close()
