"""Pictures of every screen with made-up data: python packaging/screenshots.py <folder> [width height]"""
import sys
from pathlib import Path

from PySide6.QtCore import QTimer

from saygac.ui import app as ui
from saygac.ui.controller import Controller

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
problems = []
app = ui.application()
from PySide6.QtCore import qInstallMessageHandler  # noqa: E402

qInstallMessageHandler(lambda kind, where, text: problems.append(text))
controller = Controller(True)
controller.setBudget("250")
engine = ui.load(controller)
window = engine.rootObjects()[0]
if len(sys.argv) > 3:
    window.setWidth(int(sys.argv[2])), window.setHeight(int(sys.argv[3]))
top = controller.views.tasks("month", sort="cost")[0]["key"]
steps = [("home", {"page": 0}), ("tasks", {"page": 1}), ("task", {"task": top}), ("sessions", {"page": 2}), ("agents", {"page": 3}), ("settings", {"page": 4}), ("privacy", {"reading": "privacy"})]


def take(i=0):
    if i == len(steps):
        print("\n".join(sorted(set(problems))) or "no warnings")
        return app.quit()
    for name, value in steps[i][1].items():
        window.setProperty(name, value)
    QTimer.singleShot(700, lambda: (window.grabWindow().save(str(out / f"{steps[i][0]}.png")), take(i + 1)))


QTimer.singleShot(800, take)
app.exec()
