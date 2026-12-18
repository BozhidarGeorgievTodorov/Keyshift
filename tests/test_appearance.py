"""Selection-control geometry, painting and native interaction at multiple DPI scales."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QButtonGroup, QVBoxLayout, QWidget

from keyshift.appearance import (ACCENT, BACKGROUND, CheckBox, RadioButton,
                                 configure_appearance, draw_indicator)


class AppearanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        configure_appearance(cls.app)

    def test_indicator_square_and_circle_stay_distinct_at_each_scale(self):
        for scale in (1, 1.25, 1.5, 2):
            def render(radio, checked):
                image = QImage(round(30 * scale), round(30 * scale), QImage.Format.Format_ARGB32)
                image.setDevicePixelRatio(scale)
                image.fill(QColor(BACKGROUND))
                painter = QPainter(image)
                draw_indicator(painter, QRectF(6, 6, 18, 18),
                               radio=radio, checked=checked, enabled=True)
                painter.end()
                return image
            def color(img, x, y):
                return img.pixelColor(round(x*scale), round(y*scale))
            with self.subTest(scale=scale):
                square = render(False, True)
                circle = render(True, True)
                empty_circle = render(True, False)
                # Center of the radio dot is mint, while unchecked is dark.
                self.assertEqual(color(circle, 15, 15), QColor(ACCENT))
                self.assertNotEqual(color(empty_circle, 15, 15), QColor(ACCENT))
                # The outer corner is inside the rounded square but outside
                # the circular radio, at every tested pixel density.
                self.assertGreater(color(square, 8, 8).green(), 150)
                self.assertLess(color(circle, 8, 8).green(), 130)
                for image in (square, circle, empty_circle):
                    self.assertEqual(color(image, 2, 2), QColor(BACKGROUND))

    def test_checkbox_click_space_and_fixed_geometry(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        box = CheckBox("Start with Windows")
        layout.addWidget(box)
        widget.resize(330, 80)
        widget.show()
        self.app.processEvents()
        before = (box.sizeHint(), box.size())
        self.assertFalse(box.isChecked())
        # The whole row is interactive, not just the little indicator.
        QTest.mouseClick(box, Qt.MouseButton.LeftButton, pos=QPoint(box.width()-8,box.height()//2))
        self.assertTrue(box.isChecked())
        self.assertEqual(before, (box.sizeHint(), box.size()))
        QTest.keyClick(box, Qt.Key.Key_Space)
        self.assertFalse(box.isChecked())
        self.assertEqual(before, (box.sizeHint(), box.size()))
        widget.close()

    def test_radios_remain_exclusive_and_disabled_alternative_cannot_select(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        a = RadioButton("Exit Keyshift")
        b = RadioButton("Keep running in the system tray")
        group = QButtonGroup(widget)
        group.addButton(a)
        group.addButton(b)
        for option in (a,b):
            layout.addWidget(option)
        a.setChecked(True)
        widget.show()
        self.app.processEvents()
        geometry = (a.sizeHint(), b.sizeHint(), a.size(), b.size())
        QTest.mouseClick(b, Qt.MouseButton.LeftButton)
        self.assertTrue(b.isChecked())
        self.assertFalse(a.isChecked())
        QTest.keyClick(a, Qt.Key.Key_Space)
        self.assertTrue(a.isChecked())
        self.assertFalse(b.isChecked())
        b.setEnabled(False)
        QTest.mouseClick(b, Qt.MouseButton.LeftButton)
        self.assertTrue(a.isChecked())
        self.assertFalse(b.isChecked())
        self.assertEqual(geometry, (a.sizeHint(), b.sizeHint(), a.size(), b.size()))
        widget.close()

    def test_focus_outline_is_for_keyboard_not_mouse(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        a, b = CheckBox("First"), RadioButton("Second")
        layout.addWidget(a)
        layout.addWidget(b)
        widget.show()
        self.app.processEvents()
        a.setFocus(Qt.FocusReason.TabFocusReason)
        QTest.keyClick(a, Qt.Key.Key_Tab)
        self.assertTrue(b.hasFocus())
        self.assertTrue(b._keyboard_focus)
        QTest.mouseClick(b, Qt.MouseButton.LeftButton)
        self.assertFalse(b._keyboard_focus)
        widget.close()


if __name__ == "__main__":
    unittest.main()
