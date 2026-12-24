"""Entry point of Saygac.exe. The build runs `Saygac.exe --self-test <file>` to prove nothing was left out."""
import sys


def self_test(report: str) -> int:
    import traceback
    from pathlib import Path

    def log():
        from saygac import demo
        from saygac.prices import Prices
        from saygac.store import Store
        from saygac.views import Views

        store = Store(":memory:", Prices())
        demo.fill(store)
        return Views(store).home("month", 0)["cost"]

    def certificates():
        import ssl

        assert ssl.create_default_context().cert_store_stats()["x509_ca"] > 0

    def screens():
        from PySide6.QtCore import QTimer

        from saygac.ui import app as ui
        from saygac.ui.controller import LEGAL, Controller
        from saygac.ui.tray import Tray

        app = ui.application()
        controller = Controller(True)
        engine = ui.load(controller)
        tray = Tray(app, engine, controller, engine.rootObjects()[0])
        tray.open()
        assert len(engine.rootObjects()) == 2
        assert all((LEGAL / f"{d}.{x}.md").stat().st_size > 2000 for d in ("terms", "privacy") for x in ("az", "en"))
        QTimer.singleShot(1500, app.quit)
        app.exec()

    lines, failed = [], 0
    for check in (log, certificates, screens):
        try:
            lines.append(f"ok    {check.__name__} {check() or ''}".rstrip())
        except Exception:
            failed += 1
            lines.append(f"FAIL  {check.__name__}\n{traceback.format_exc()}")
    Path(report).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return 1 if failed else 0


if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
    sys.exit(self_test(sys.argv[2]))

from saygac.__main__ import main  # noqa: E402

sys.exit(main())
