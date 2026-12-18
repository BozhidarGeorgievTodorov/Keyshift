"""Shared visual system and DPI-independent selection indicators for Keyshift."""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRect, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtWidgets import QCheckBox, QRadioButton

BACKGROUND = "#17191c"
SURFACE = "#1e2226"
TEXT = "#eef0f2"
MUTED = "#a9b0b8"
DISABLED = "#717b85"
ACCENT = "#9de2b9"
ACCENT_INK = "#142a20"

STYLE = """
QWidget {
    background: #17191c; color: #eef0f2;
    font-family: 'Segoe UI'; font-size: 13px;
}
QLabel#heading { font-size: 26px; font-weight: 650; color: #f5f6f7; }
QLabel#dialogTitle { font-size: 23px; font-weight: 650; color: #f5f6f7; }
QLabel#secondary { color: #a9b0b8; }
QLabel#section { font-size: 15px; font-weight: 600; }
QLabel#fieldLabel { color: #d6dade; font-weight: 600; }
QLabel#status { color: #a9b0b8; font-size: 12px; }
QLabel#status[error="true"] { color: #ffb6b6; }
QFrame#separator { background: #30353b; border: 0; min-height: 1px; max-height: 1px; }
QPushButton {
    background: #292e33; border: 1px solid #3b424a;
    border-radius: 7px; padding: 8px 14px; min-height: 22px; font-weight: 500;
}
QPushButton:hover { background: #343a40; border-color: #505961; }
QPushButton:pressed { background: #22272b; border-color: #616d75; }
QPushButton:focus { border-color: #9de2b9; }
QPushButton:disabled { background: #23272b; color: #78818a; border-color: #31373d; }
QPushButton#primary, QPushButton#toggle:checked {
    background: #9de2b9; color: #142a20; border-color: #9de2b9; font-weight: 650;
}
QPushButton#primary:hover, QPushButton#toggle:checked:hover {
    background: #b7f0cc; border-color: #b7f0cc;
}
QPushButton#primary:pressed, QPushButton#toggle:checked:pressed {
    background: #82cda3; border-color: #82cda3;
}
QPushButton#primary:focus, QPushButton#toggle:checked:focus { border-color: #e6ffef; }
QPushButton#primary:disabled { background: #293a31; color: #96ae9f; border-color: #3a4c41; }
QPushButton#toggle:!checked { background: #322e25; color: #e8c788; border-color: #645338; font-weight: 650; }
QPushButton#toggle:!checked:hover { background: #403727; border-color: #8b7146; }
QPushButton#toggle:!checked:focus { border-color: #e8c788; }
QPushButton#capture {
    text-align: left; padding: 12px 14px; min-height: 24px;
    background: #202429; border-color: #414951; font-weight: 500;
}
QPushButton#capture:hover { background: #292f34; border-color: #67737d; }
QPushButton#capture:focus { border-color: #9de2b9; }
QPushButton#capture[captureState="empty"] { color: #a9b0b8; }
QPushButton#capture[captureState="selected"] { color: #eef0f2; font-weight: 600; }
QPushButton#capture[captureState="waiting"] {
    background: #25392f; border: 1px solid #9de2b9; color: #b7f0cc; font-weight: 600;
}
QPushButton#exit { color: #ffb6b6; background: #32282b; border-color: #69444c; }
QPushButton#exit:hover { background: #453035; border-color: #925b64; }
QPushButton#exit:pressed { background: #2a2023; }
QPushButton#exit:focus { border-color: #ffb6b6; }
QFrame#panel { background: #1e2226; border: 1px solid #343a40; border-radius: 9px; }
QStackedWidget { background: transparent; }
QWidget#emptyState, QWidget#emptyState QLabel { background: transparent; }
QTableWidget {
    background: #1e2226; alternate-background-color: #24292e; border: 0;
    gridline-color: #343a40; selection-background-color: #314a3c;
    selection-color: #f0fff6; outline: 0;
}
QTableWidget::item { padding: 10px 12px; border: 0; outline: 0; }
QTableWidget::item:selected { background: #314a3c; color: #f0fff6; }
QHeaderView { background: #252a2f; }
QHeaderView::section {
    background: #252a2f; color: #b9c0c8; padding: 11px 12px;
    border: 0; border-bottom: 1px solid #3a424a; font-weight: 600;
}
QScrollBar:vertical { width: 10px; background: #1e2226; margin: 0; }
QScrollBar:horizontal { height: 10px; background: #1e2226; margin: 0; }
QScrollBar::handle { background: #48515a; border: 2px solid #1e2226; border-radius: 5px; min-height: 28px; min-width: 28px; }
QScrollBar::handle:hover { background: #63707a; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QMenu { background: #252a2f; border: 1px solid #424c55; padding: 5px; }
QMenu::item { padding: 7px 24px 7px 12px; border-radius: 4px; }
QMenu::item:selected { background: #314a3c; color: #f0fff6; }
QMenu::item:disabled { color: #78818a; }
QMenu::separator { height: 1px; background: #41474e; margin: 5px 8px; }
QToolTip { color: #eef0f2; background: #30363c; border: 1px solid #515c65; padding: 5px; }
"""


def configure_appearance(app):
    """Apply a consistent dark palette even to Qt's native dialog controls."""
    app.setStyle("Fusion")
    palette = QPalette()
    roles = QPalette.ColorRole
    for role, color in (
        (roles.Window, BACKGROUND), (roles.WindowText, TEXT),
        (roles.Base, SURFACE), (roles.AlternateBase, "#24292e"),
        (roles.Text, TEXT), (roles.Button, "#292e33"),
        (roles.ButtonText, TEXT), (roles.Highlight, "#314a3c"),
        (roles.HighlightedText, "#f0fff6"), (roles.ToolTipBase, "#30363c"),
        (roles.ToolTipText, TEXT), (roles.PlaceholderText, MUTED),
    ):
        palette.setColor(role, QColor(color))
    for role in (roles.Text, roles.WindowText, roles.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(DISABLED))
    app.setPalette(palette)
    app.setStyleSheet(STYLE)


def settings_icon() -> QIcon:
    """A monochrome gear rendered at a high resolution, without emoji fonts."""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.scale(4, 4)
    painter.setPen(QPen(QColor("#c1c8cf"), 1.35, Qt.PenStyle.SolidLine,
                       Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
    outline = QPainterPath()
    for i in range(32):
        angle = math.tau * i / 32
        radius = 6.6 if i % 4 in (1, 2) else 5.2
        point = QPointF(8 + radius * math.cos(angle), 8 + radius * math.sin(angle))
        if i == 0:
            outline.moveTo(point)
        else:
            outline.lineTo(point)
    outline.closeSubpath()
    painter.drawPath(outline)
    painter.drawEllipse(QRectF(5.8, 5.8, 4.4, 4.4))
    painter.end()
    return QIcon(pixmap)


def draw_indicator(painter, rect, *, radio, checked, enabled, hovered=False, focused=False):
    """Draw independent square checkbox and circular radio control shapes.

    The logical 18 px bounding box never changes with selection. QPainter
    rasterizes at the widget's DPI; there is no state-dependent QSS border.
    """
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    shape = QRectF(rect).adjusted(0.75, 0.75, -0.75, -0.75)
    if focused and enabled:
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#9de2b9"), 1))
        ring = QRectF(rect).adjusted(-2.0, -2.0, 2.0, 2.0)
        if radio:
            painter.drawEllipse(ring)
        else:
            painter.drawRoundedRect(ring, 5, 5)
    border = "#5b6570" if enabled else "#424a51"
    if hovered and enabled:
        border = "#87969f"
    if checked and enabled:
        border = ACCENT
    elif checked:
        border = "#6e8b79"
    painter.setPen(QPen(QColor(border), 1.5))
    if radio:
        painter.setBrush(QColor("#20252a" if enabled else "#22262a"))
        painter.drawEllipse(shape)
        if checked:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(ACCENT if enabled else "#6e8b79"))
            dot = QRectF(0, 0, 8, 8)
            dot.moveCenter(rect.center())
            painter.drawEllipse(dot)
    else:
        painter.setBrush(QColor((ACCENT if enabled else "#6e8b79") if checked
                                else "#20252a" if enabled else "#22262a"))
        painter.drawRoundedRect(shape, 4, 4)
        if checked:
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(ACCENT_INK), 2.0, Qt.PenStyle.SolidLine,
                               Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
            check = QPainterPath()
            check.moveTo(rect.left() + 4.3, rect.top() + 9.0)
            check.lineTo(rect.left() + 7.6, rect.top() + 12.2)
            check.lineTo(rect.left() + 13.7, rect.top() + 5.8)
            painter.drawPath(check)
    painter.restore()


class _SelectionControl:
    """Keep the original Qt button behavior, focus, signals and accessibility."""

    radio = False
    indicator_size = 18
    gap = 11
    inset = 7

    def sizeHint(self):
        return QSize(self.fontMetrics().horizontalAdvance(self.text()) +
                     self.indicator_size + self.gap + 2 * self.inset, 34)

    def minimumSizeHint(self):
        return self.sizeHint()

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.underMouse() and self.isEnabled():
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#23282c"))
            painter.drawRoundedRect(QRectF(self.rect()).adjusted(0, 1, -1, -1), 6, 6)
        indicator = QRectF(self.inset, (self.height() - self.indicator_size) / 2,
                           self.indicator_size, self.indicator_size)
        draw_indicator(painter, indicator, radio=self.radio,
                       checked=self.isChecked(), enabled=self.isEnabled(),
                       hovered=self.underMouse(), focused=self.hasFocus() and getattr(self, "_keyboard_focus", False))
        start = self.inset + self.indicator_size + self.gap
        label = QRect(start, 0, max(0, self.width() - start - self.inset), self.height())
        painter.setFont(self.font())
        painter.setPen(QColor(TEXT if self.isEnabled() else DISABLED))
        painter.drawText(label, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
                         self.text())
        painter.end()

    def focusInEvent(self, event):
        self._keyboard_focus = event.reason() in (
            Qt.FocusReason.TabFocusReason, Qt.FocusReason.BacktabFocusReason,
            Qt.FocusReason.ShortcutFocusReason,
        )
        super().focusInEvent(event)
        self.update()

    def focusOutEvent(self, event):
        self._keyboard_focus = False
        super().focusOutEvent(event)
        self.update()

    def keyPressEvent(self, event):
        self._keyboard_focus = True
        self.update()
        super().keyPressEvent(event)

    def mousePressEvent(self, event):
        self._keyboard_focus = False
        self.update()
        super().mousePressEvent(event)

    def enterEvent(self, event):
        super().enterEvent(event)
        self.update()

    def leaveEvent(self, event):
        super().leaveEvent(event)
        self.update()


class CheckBox(_SelectionControl, QCheckBox):
    """Independent on/off option, with a square outline and a tick."""


class RadioButton(_SelectionControl, QRadioButton):
    """Exclusive alternative, with circular outline and central dot."""
    radio = True
