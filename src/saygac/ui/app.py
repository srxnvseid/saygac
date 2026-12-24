"""Starts the window and the icon next to the clock."""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtCore import Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QAction, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from ..files import app_home
from . import native
from .controller import Controller

QML = Path(__file__).parent / "qml"


def application() -> QApplication:
    # the installed app has no console, so Qt's messages would be lost
    qInstallMessageHandler(lambda kind, where, text: logging.getLogger("saygac.ui").warning("%s", text))
    native.set_app_id()
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("Saygac")
    app.setOrganizationName("Saygac")
    app.setWindowIcon(QIcon(str(QML / "icons" / "app.svg")))
    app.styleHints().setColorScheme(Qt.ColorScheme.Dark)  # always dark, whatever Windows uses
    return app


def load(controller: Controller, show: bool = True) -> QQmlApplicationEngine:
    QQuickStyle.setStyle("FluentWinUI3" if sys.platform == "win32" else "Fusion")
    engine = QQmlApplicationEngine()
    engine.setInitialProperties({"app": controller})
    engine.load(QUrl.fromLocalFile(str(QML / "Main.qml")))
    if not engine.rootObjects():
        raise RuntimeError("The window could not be created. The log has the details.")
    window = engine.rootObjects()[0]
    if show:
        window.show()
    native.paint_title_bar(window)
    return engine


def run_app(demo: bool = False, hidden: bool = False) -> int:
    if not demo:
        app_home().mkdir(parents=True, exist_ok=True)
        logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s",
                            handlers=[RotatingFileHandler(app_home() / "saygac.log", maxBytes=300_000, backupCount=1, encoding="utf-8")])
    app = application()
    one = native.OneWindow()
    if not demo and not one.first():
        return 0
    controller = Controller(demo)
    tray_works = QSystemTrayIcon.isSystemTrayAvailable()
    engine = load(controller, show=not (hidden and tray_works))
    window = engine.rootObjects()[0]

    def show() -> None:
        window.show()
        window.raise_()
        window.requestActivate()

    one.asked.connect(show)
    if tray_works and not demo:
        app.setQuitOnLastWindowClosed(False)
        tray = QSystemTrayIcon(app.windowIcon(), app)
        menu = QMenu()
        stop = QAction("Stop the running task", menu)
        for item, action in ((QAction("Open Saygac", menu), show), (stop, controller.stopTask), (QAction("Quit", menu), app.quit)):
            item.triggered.connect(action)
            menu.addAction(item)
        tray.setContextMenu(menu)
        tray.activated.connect(lambda why: show() if why == QSystemTrayIcon.ActivationReason.Trigger else None)

        def follow() -> None:
            running = controller.store.running()
            stop.setVisible(running is not None)
            tray.setToolTip(f"Saygac: {running['name']}"[:120] if running else "Saygac")

        controller.changed.connect(follow)
        controller.notify.connect(lambda title, text: tray.showMessage(title, text, app.windowIcon()))
        follow()
        tray.show()
    code = app.exec()
    controller.close()
    del engine
    return code
