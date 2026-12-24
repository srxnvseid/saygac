"""Starts the window and the icon next to the clock."""
from __future__ import annotations

import logging
import sys
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import Qt, QUrl, qInstallMessageHandler
from PySide6.QtGui import QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from ..files import app_home
from . import native
from .controller import Controller
from .native import QML
from .tray import Tray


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
    controller.setShown(show)
    window.visibleChanged.connect(controller.setShown)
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
    engine = load(controller, show=not (hidden and tray_works and controller.termsAccepted))
    window = engine.rootObjects()[0]

    def show() -> None:
        window.show()
        window.raise_()
        window.requestActivate()

    one.asked.connect(show)
    if tray_works and not demo:
        app.setQuitOnLastWindowClosed(False)
        tray = Tray(app, engine, controller, window)  # noqa: F841  kept until the app ends
    code = app.exec()
    controller.close()
    del engine
    return code
