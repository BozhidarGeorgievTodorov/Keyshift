"""Local, single-purpose IPC: a second launch requests the existing GUI."""
from __future__ import annotations

import ctypes as c
import hashlib
import os
from pathlib import Path
import sys
import time

from PySide6.QtNetwork import QLocalServer, QLocalSocket


def endpoint_name() -> str:
    # Match the mutex's per-session scope and isolate endpoints by user.
    session = 0
    if sys.platform == "win32":
        query = c.windll.kernel32.ProcessIdToSessionId
        query.argtypes = [c.c_uint32, c.POINTER(c.c_uint32)]
        query.restype = c.c_int32
        value = c.c_uint32()
        if query(os.getpid(), c.byref(value)):
            session = value.value
    user = os.environ.get("USERPROFILE", str(Path.home())).casefold()
    digest = hashlib.sha256(user.encode("utf-8")).hexdigest()[:16]
    return f"Keyshift-{digest}-{session}"


class InstanceEndpoint:
    """Only a local connection is accepted, with no arbitrary commands or data."""

    def __init__(self, name, on_show, parent=None):
        self.server = QLocalServer(parent)
        self.on_show = on_show
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._receive)
        if not self.server.listen(name):
            raise OSError(self.server.errorString())

    def _receive(self):
        while self.server.hasPendingConnections():
            socket = self.server.nextPendingConnection()
            if socket is not None:
                self.on_show()
                socket.close()
                socket.deleteLater()

    def close(self):
        self.server.close()


def request_show(name: str, timeout_ms: int = 1500) -> bool:
    """Handle launches during startup without spawning another keyboard hook."""
    deadline = time.monotonic() + timeout_ms / 1000
    while True:
        socket = QLocalSocket()
        socket.connectToServer(name)
        remaining = max(0, int((deadline - time.monotonic()) * 1000))
        if socket.waitForConnected(min(200, remaining)):
            socket.disconnectFromServer()
            return True
        socket.abort()
        if time.monotonic() >= deadline:
            return False
        time.sleep(0.05)
