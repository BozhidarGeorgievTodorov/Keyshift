"""Local IPC does not send keys or commands; a connection requests reopening."""
import os
import sys
import unittest
from uuid import uuid4
from unittest.mock import Mock, patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication
from PySide6.QtTest import QTest
from keyshift.instance import InstanceEndpoint, endpoint_name, request_show


class InstanceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def test_endpoint_name_is_stable(self):
        self.assertEqual(endpoint_name(), endpoint_name())
        self.assertTrue(endpoint_name().startswith("Keyshift-"))

    def test_connection_requests_existing_window(self):
        name = f"Keyshift-test-{uuid4().hex}"
        calls = []
        try:
            endpoint = InstanceEndpoint(name, lambda: calls.append("show"))
        except OSError as error:
            if sys.platform != "win32" and "Unknown error 1" in str(error):
                self.skipTest("This environment does not permit local socket binding.")
            raise
        try:
            self.assertTrue(request_show(name, 400))
            for _ in range(10):
                QTest.qWait(20)
                if calls:
                    break
            self.assertEqual(calls, ["show"])
        finally:
            endpoint.close()

    def test_server_dispatches_show_without_reading_data(self):
        with patch("keyshift.instance.QLocalServer") as server_type:
            server = server_type.return_value
            server.listen.return_value = True
            server.hasPendingConnections.side_effect = [True, False]
            socket = Mock()
            server.nextPendingConnection.return_value = socket
            callback = Mock()
            endpoint = InstanceEndpoint("test", callback)
            endpoint._receive()
            callback.assert_called_once_with()
            socket.close.assert_called_once_with()
            socket.deleteLater.assert_called_once_with()
            socket.readAll.assert_not_called()
            endpoint.close()

    def test_client_requests_show_and_disconnects(self):
        with patch("keyshift.instance.QLocalSocket") as socket_type:
            socket = socket_type.return_value
            socket.waitForConnected.return_value = True
            self.assertTrue(request_show("test"))
            socket.connectToServer.assert_called_once_with("test")
            socket.disconnectFromServer.assert_called_once_with()

    def test_missing_endpoint_returns_without_hanging(self):
        self.assertFalse(request_show(f"Keyshift-test-{uuid4().hex}", 75))


if __name__ == "__main__":
    unittest.main()
