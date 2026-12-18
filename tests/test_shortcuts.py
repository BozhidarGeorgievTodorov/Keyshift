from pathlib import Path
import tempfile
import unittest
from uuid import UUID

from keyshift.shortcuts import GUID, check, windowed_launch


class ShortcutTests(unittest.TestCase):
    def test_launch_resolves_windowed_interpreter_and_script(self):
        with tempfile.TemporaryDirectory(prefix="Keyshift with spaces ") as directory:
            root = Path(directory)
            interpreter = root / "python.exe"
            pythonw = root / "pythonw.exe"
            script = root / "Keyshift.pyw"
            pythonw.touch()
            script.touch()
            self.assertEqual(windowed_launch(root / "keyshift.py", interpreter),
                             (pythonw.resolve(), script.resolve()))
            self.assertEqual(windowed_launch(script, pythonw),
                             (pythonw.resolve(), script.resolve()))

    def test_missing_pythonw(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with self.assertRaisesRegex(OSError, "pythonw"):
                windowed_launch(root / "Keyshift.pyw", root / "python.exe")

    def test_missing_script(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "pythonw.exe").touch()
            with self.assertRaisesRegex(OSError, "Keyshift.pyw"):
                windowed_launch(root / "keyshift.py", root / "python.exe")

    def test_guid_native_representation(self):
        value = "000214F9-0000-0000-C000-000000000046"
        self.assertEqual(bytes(GUID.parse(value)), UUID(value).bytes_le)

    def test_hresult_failures(self):
        check(0, "test")
        check(1, "test")
        with self.assertRaisesRegex(OSError, "0x80004005"):
            check(-2147467259, "test")


if __name__ == "__main__":
    unittest.main()
