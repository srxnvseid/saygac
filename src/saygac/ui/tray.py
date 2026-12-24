"""The icon next to the clock: today's cost when you point at it, a small window when you click it."""
from __future__ import annotations

import time

from PySide6.QtCore import QObject, QPoint, QRect, QUrl
from PySide6.QtGui import QAction, QCursor, QGuiApplication
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from . import native

GAP = 12  # between the small window and the edges of the screen, as in Windows 11


class Tray(QObject):
    def __init__(self, app, engine, controller, window):
        super().__init__(app)
        self.app, self.controller, self.window, self._closed = app, controller, window, 0.0
        engine.load(QUrl.fromLocalFile(str(native.QML / "Tray.qml")))
        self.flyout = engine.rootObjects()[-1]
        self.flyout.visibleChanged.connect(self._on_visible)
        self.flyout.heightChanged.connect(self._place)
        self.flyout.openApp.connect(self.show_window)
        self.flyout.startTask.connect(self._start_task)

        self.icon, self.menu = QSystemTrayIcon(app.windowIcon(), self), QMenu()
        self.stop = QAction("Stop the running task", self.menu)
        for item, action in ((QAction("Open Saygac", self.menu), self.show_window), (self.stop, controller.stopTask), (QAction("Quit", self.menu), app.quit)):
            item.triggered.connect(action)
            self.menu.addAction(item)
        self.icon.setContextMenu(self.menu)
        self.icon.activated.connect(self._on_activated)
        controller.changed.connect(self.follow)
        controller.notify.connect(lambda title, text: self.icon.showMessage(title, text, app.windowIcon()))
        self.follow()
        self.icon.show()

    def follow(self) -> None:
        now = self.controller.tray
        self.stop.setVisible(bool(now["running"]))
        lines = [f"Saygac: {now['cost']} today", f"{now['spent']} this month"]
        if now["running"]:
            lines.append(now["running"]["name"])
        self.icon.setToolTip("\n".join(lines)[:120] if self.controller.termsAccepted else "Saygac")

    def show_window(self) -> None:
        self.flyout.hide()
        self.window.show()
        self.window.raise_()
        self.window.requestActivate()

    def _start_task(self) -> None:
        self.show_window()
        self.window.startTask()

    def _on_activated(self, why) -> None:
        if why == QSystemTrayIcon.ActivationReason.DoubleClick or (why == QSystemTrayIcon.ActivationReason.Trigger and not self.controller.termsAccepted):
            self.show_window()
        elif why == QSystemTrayIcon.ActivationReason.Trigger and time.monotonic() - self._closed > 0.3:  # the click that closed it does not open it again
            self.open()

    def open(self) -> None:
        self.controller.newDay()
        self._place()
        self.flyout.show()
        native.round_corners(self.flyout)
        self.flyout.raise_()
        self.flyout.requestActivate()

    def _on_visible(self, visible: bool) -> None:
        if not visible:
            self._closed = time.monotonic()

    def _place(self) -> None:
        """Next to the clock, wherever the taskbar is."""
        icon = self.icon.geometry() if hasattr(self, "icon") else QRect()
        point = icon.center() if icon.isValid() else QCursor.pos()
        screen = QGuiApplication.screenAt(point) or QGuiApplication.primaryScreen()
        free, w, h = screen.availableGeometry(), self.flyout.width(), self.flyout.height()
        x = min(max(point.x() - w // 2, free.left() + GAP), free.right() - w - GAP)
        y = min(max(point.y() - h // 2, free.top() + GAP), free.bottom() - h - GAP)
        self.flyout.setPosition(QPoint(x, y))
