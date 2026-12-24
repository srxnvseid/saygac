"""Small Windows touches that Qt does not offer itself."""
from __future__ import annotations

import ctypes
import os
import sys
from pathlib import Path

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

QML = Path(__file__).parent / "qml"
WINDOWS_11 = 22000
CORNERS, ROUND = 33, 2
CAPTION_COLOR = 35


def set_app_id() -> None:
    """Gives the taskbar button its own icon and group."""
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("srxnvseid.Saygac")


def paint_title_bar(window) -> None:
    """Title bar in the colour of the page, so the window looks like one surface (Windows 11)."""
    if sys.platform == "win32" and sys.getwindowsversion().build >= WINDOWS_11:
        c = window.color()
        value = ctypes.c_int(c.red() | c.green() << 8 | c.blue() << 16)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(
            ctypes.c_void_p(int(window.winId())), CAPTION_COLOR, ctypes.byref(value), ctypes.sizeof(value))


def round_corners(window) -> None:
    """Windows 11 gives round corners and a shadow only to windows that ask for them when they have no title bar."""
    if sys.platform == "win32" and sys.getwindowsversion().build >= WINDOWS_11:
        value = ctypes.c_int(ROUND)
        ctypes.windll.dwmapi.DwmSetWindowAttribute(ctypes.c_void_p(int(window.winId())), CORNERS, ctypes.byref(value), ctypes.sizeof(value))


class OneWindow(QObject):
    """Starting Saygac a second time shows the window that is already there."""

    asked = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.name = f"saygac-{os.environ.get('USERNAME', 'user')}"
        self.server = QLocalServer(self)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._on_connection)

    def _on_connection(self) -> None:
        self.server.nextPendingConnection().close()
        self.asked.emit()

    def first(self) -> bool:
        socket = QLocalSocket()
        socket.connectToServer(self.name)
        if socket.waitForConnected(500):
            return False
        QLocalServer.removeServer(self.name)
        self.server.listen(self.name)
        return True
