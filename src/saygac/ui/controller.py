"""The bridge between the log and the screens."""
from __future__ import annotations

import logging
import sys
import threading
import time
from datetime import date
from pathlib import Path

from PySide6.QtCore import Property, QObject, QTimer, QUrl, Signal, Slot
from PySide6.QtGui import QDesktopServices, QGuiApplication

from .. import __version__, demo, updates
from ..files import app_home, read_settings, save_settings
from ..prices import COLUMNS, Prices, plain
from ..readers import AGENTS, read_all
from ..store import Store
from ..views import COLOURS, LIVE, Views, money, new_plan

TERMS = 4  # raise it when the terms or the privacy policy change, and they are shown again
EVERY = 5  # seconds between two looks at the agents' logs
AGAIN = 15 * 60 * 1000  # milliseconds until a failed check or download is tried again
RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
LEGAL = Path(__file__).parents[1] / "legal"
log = logging.getLogger("saygac")


class Controller(QObject):
    changed = Signal()
    updatesChanged = Signal()
    said = Signal(str, str)
    notify = Signal(str, str)
    _scanned = Signal(bool, int, object)
    _checked = Signal(object, str)
    _downloaded = Signal(object, str, str)
    _progress = Signal(int)

    def __init__(self, demo_mode: bool = False):
        super().__init__()
        self._demo = demo_mode
        self.settings = read_settings()
        self.store = Store(":memory:" if demo_mode else app_home() / "usage.db", Prices(self.settings["prices"]))
        self.views = Views(self.store)
        self._span, self._first, self._problems = "month", not demo_mode, {}
        self._summed = self._span  # the period the sums at hand are about, a moment behind the chosen one
        self._stop, self._wake, self._redo = threading.Event(), threading.Event(), False
        self._releases, self._update_text, self._busy, self._percent = [], "", "", 0
        self._quiet = False  # the download was not asked for: nothing is installed after it
        self._updated = not demo_mode and self._just_updated()
        self._thread: threading.Thread | None = None
        self._shown, self._cold, self._turn, self._open = True, False, 0, ""
        self._home: dict | None = None
        self._tray: dict | None = None
        self._day = date.today()
        self._scanned.connect(self._on_scanned)
        self._checked.connect(self._on_checked)
        self._downloaded.connect(self._on_downloaded)
        self._progress.connect(self._on_progress)
        if demo_mode:
            demo.fill(self.store)
            self.settings |= {"plans": demo.PLANS, "extras": {}}
        else:
            self._begin()
        self._take_payments()
        self._daily = QTimer(self, interval=24 * 3600 * 1000)
        self._daily.timeout.connect(self._look_for_updates)
        self._daily.start()
        self._again = QTimer(self, interval=AGAIN, singleShot=True)
        self._again.timeout.connect(self._look_for_updates)
        QTimer.singleShot(4000, self._look_for_updates)
        QTimer.singleShot(1000, self._tell_updated)

    # ------------------------------------------------------------ reading in the background

    def _begin(self) -> None:
        if self.termsAccepted and not self._thread:  # nothing is read before the terms are accepted
            self.store.led = True  # a write by the reader must not make the window add up the log itself
            self._thread = threading.Thread(target=self._watch, daemon=True, name="reader")
            self._thread.start()

    def _watch(self) -> None:
        store = Store(app_home() / "usage.db", self.store.prices)
        while not self._stop.is_set():
            try:
                turn, cold, self._cold = self._turn, self._cold, False
                store.prices, before = self.store.prices, store.db.total_changes
                store.load_rules()
                problems = read_all(store, self.settings["off"])
                if self._redo:  # a task was changed while the logs were being read
                    self._redo = False
                    store.assign()
                news = store.db.total_changes != before or problems != self._problems or self._first or cold or self._rested()
                self._problems = problems
                self._scanned.emit(news, turn, self._add_up(store) if news else {})
            except Exception:
                log.exception("reading failed")
                self._cold = True  # what was read before it failed still has to reach the screens
            self._wake.wait(EVERY)
            self._wake.clear()
        store.db.close()

    def _add_up(self, store: Store) -> dict:
        """The slow sums of every screen, worked out here so that the window never waits for them."""
        views, budget = Views(store), self.settings["budget"]
        views.plans, views.extras = self.views.plans, self.views.extras
        views.home(self._span, budget)
        views.tray(budget)
        if self._shown:
            views.sessions(self._span)
            store.groups("agent")
            views.models()
            if key := self._open:
                views.task(key)
        return dict(store.sums)

    def _rested(self) -> bool:
        """A session shown as working now has gone quiet, which writes nothing to the log."""
        return any(time.time() - s["last"] >= LIVE for s in (self._home or {}).get("live", []))

    def setShown(self, shown: bool) -> None:
        """While the window is hidden only the sums for the icon and the budget are worked out."""
        if shown and not self._shown:
            self._cold = True
            self._wake.set()
        self._shown = shown

    def _on_scanned(self, news: bool, turn: int, sums: dict) -> None:
        self._first = False
        if sums and turn != self._turn:  # something was changed here in the meantime, so these sums are old
            self._cold = True
            self._wake.set()
            return
        if sums:
            self._summed = self._span
            self.store.take(sums)
        if news or self._day != date.today():
            self._refresh()
            self._watch_budget()

    def _watch_budget(self) -> None:
        budget = self.settings["budget"]
        if not budget:
            return
        spent = self._get_home()["spentUsd"]
        level = 100 if spent >= budget else 80 if spent >= budget * 0.8 else 0
        mark = f"{date.today():%Y-%m}:{budget:g}:{level}"
        if level and self.settings["warned"] != mark:
            self.settings = save_settings(warned=mark)
            self.notify.emit("Monthly budget", f"{money(spent)} of {money(budget)} is used this month, at API prices.")

    def close(self) -> None:
        self._stop.set()
        self._wake.set()
        if self._thread:
            self._thread.join(3)

    # ------------------------------------------------------------ what the screens read

    version = Property(str, lambda self: __version__, constant=True)
    demo = Property(bool, lambda self: self._demo, constant=True)
    columns = Property("QVariantList", lambda self: COLUMNS, constant=True)
    termsAccepted = Property(bool, lambda self: self._demo or self.settings["accepted"] >= TERMS, notify=changed)
    loading = Property(bool, lambda self: self._first, notify=changed)
    turn = Property(int, lambda self: self._turn, notify=changed)  # a page that has read this turn is up to date

    def _refresh(self) -> None:
        """The only way to say something changed. Screens read again during emit, so the old summary goes first."""
        self._home = self._tray = None
        self._turn += 1
        self._open = ""  # an open task asks again
        self._day = date.today()
        self.changed.emit()

    def _get_home(self) -> dict:
        if self._home is None:  # several places read it, and it is worked out once per change
            self._home = self.views.home(self._summed, self.settings["budget"])
        return self._home

    home = Property("QVariantMap", _get_home, notify=changed)

    def _get_tray(self) -> dict:
        if self._tray is None:
            self._tray = self.views.tray(self.settings["budget"])
        return self._tray

    tray = Property("QVariantMap", _get_tray, notify=changed)

    def newDay(self) -> None:
        if self._day != date.today():
            self._refresh()

    running = Property(bool, lambda self: self.store.running() is not None, notify=changed)
    budget = Property(float, lambda self: float(self.settings["budget"]), notify=changed)
    folder = Property(str, lambda self: str(app_home()), constant=True)

    def _set_span(self, span: str) -> None:
        if span != self._span:
            self._span = span
            if self._thread and not self._first:  # the reader adds it up and then says it changed
                self._turn += 1
                self._cold = True
                self._wake.set()
            else:
                self._summed = span
                self._refresh()

    span = Property(str, lambda self: self._span, _set_span, notify=changed)

    @Slot(str, str, result="QVariantList")
    def tasks(self, text: str, sort: str):
        return self.views.tasks(self._summed, text, sort)

    @Slot(str, result="QVariantList")
    def allTasks(self, text: str):
        return self.views.tasks("all", text)[:200]

    @Slot(str, result="QVariantList")
    def sessions(self, text: str):
        return self.views.sessions(self._summed, text)

    @Slot(str, result="QVariantMap")
    def task(self, key: str):
        self._open = key
        return self.views.task(key)

    @Slot(result="QVariantList")
    def models(self):
        return self.views.models()

    @Slot(result="QVariantList")
    def projects(self):
        rows = self.store.db.execute("SELECT project FROM responses WHERE project != '' GROUP BY project ORDER BY max(ts) DESC LIMIT 60")
        return [{"text": "Any folder", "key": ""}] + [{"text": r[0], "key": r[0]} for r in rows]

    @Slot(result="QVariantList")
    def agents(self):
        used, result = {r["agent"]: self.views.row(r) for r in self.store.groups("agent")}, []
        for agent in AGENTS:
            mine = used.get(agent.key)
            found = bool(mine) if self._demo else bool(agent.folders())
            on = agent.key not in self.settings["off"]
            if agent.key in self._problems:
                text = "Its log could not be read this time. Saygac tries again on its own."
            elif not on:
                text = "Turned off. What was logged before stays."
            elif not getattr(agent, "counted", True):
                text = f"{mine['sessions'] if mine else 0} sessions. It keeps its token numbers in your online account, so only sessions and times are listed."
            else:
                text = f"{mine['sessions']} sessions, {mine['tokens'] or 0} tokens, last used {mine['when']}" if mine else "Found, nothing used yet"
            result.append({"key": agent.key, "name": agent.name, "text": text, "found": found, "on": on, "colour": COLOURS[agent.key],
                           "cost": mine["cost"] if mine and getattr(agent, "counted", True) else ""})
        return sorted(result, key=lambda a: not a["found"])

    @Slot(str, str, result="QVariantList")
    def legal(self, which: str, language: str):
        return [p.strip() for p in (LEGAL / f"{which}.{language}.md").read_text(encoding="utf-8").split("\n\n") if p.strip()]

    # ------------------------------------------------------------ what the screens do

    def _edited(self) -> None:
        self._redo = True
        self._refresh()

    @Slot()
    def acceptTerms(self) -> None:
        self.settings = save_settings(accepted=TERMS)
        self._begin()
        self._refresh()
        self._tell_updated()

    @Slot(str, str)
    def startTask(self, name: str, project: str) -> None:
        if name.strip():
            self.store.start(name, project)
            self._edited()

    @Slot()
    def stopTask(self) -> None:
        self.store.stop()
        self._edited()

    @Slot(str, str)
    def rename(self, key: str, name: str) -> None:
        self.store.rename(key, name)
        self._refresh()

    @Slot(str, str)
    def merge(self, key: str, into: str) -> None:
        self.store.merge(key, into)
        self._edited()

    @Slot(str)
    def split(self, key: str) -> None:
        self.store.split(key)
        self._edited()

    @Slot(str)
    def removeTask(self, key: str) -> None:
        self.store.remove(key)
        self._edited()

    @Slot(str, str, str)
    def moveSession(self, agent: str, session: str, key: str) -> None:
        self.store.move(agent, session, key or None)
        self._edited()

    @Slot(str, bool)
    def useAgent(self, key: str, on: bool) -> None:
        self.settings = save_settings(off=sorted(set(self.settings["off"]) - {key} | (set() if on else {key})))
        self._wake.set()
        self._refresh()

    @Slot(str, result=bool)
    def setBudget(self, text: str) -> bool:
        try:
            value = float(text.replace("$", "").replace(",", ".").strip() or 0)
            assert 0 <= value < 1e7
        except (ValueError, AssertionError):
            self.said.emit("bad", "Type the budget as a number, for example 50.")
            return False
        if not self._demo:
            self.settings = save_settings(budget=value)
        else:
            self.settings["budget"] = value
        self._refresh()
        self._watch_budget()
        return True

    def _take_payments(self) -> None:
        self.views.plans, self.views.extras = self.settings["plans"], self.settings["extras"]

    @Slot(result="QVariantList")
    def payments(self):
        month = f"{date.today():%Y-%m}"
        return [{"key": a["key"], "name": a["name"], "extra": self.views.extras.get(month, {}).get(a["key"], 0),
                 "plan": self.views.pays(a["key"], month) - self.views.extras.get(month, {}).get(a["key"], 0)} for a in self.agents() if a["found"]]

    @Slot("QVariantList", result=bool)
    def setPayments(self, rows) -> bool:
        """Rows of agent, plan each month and extra this month. An empty field is nothing."""
        month, plans, extra = f"{date.today():%Y-%m}", dict(self.settings["plans"]), dict(self.settings["extras"].get(f"{date.today():%Y-%m}", {}))
        try:
            for key, *typed in rows:
                plan, more = (float(str(v).replace("$", "").replace(",", ".").strip() or 0) for v in typed)
                assert 0 <= plan < 1e6 and 0 <= more < 1e6
                plans[key], extra[key] = new_plan(plans.get(key, []), plan, month), more
        except (ValueError, AssertionError):
            self.said.emit("bad", "Type what you pay as numbers, for example 20.")
            return False
        changes = {"plans": {k: v for k, v in plans.items() if v}, "extras": self.settings["extras"] | {month: {k: v for k, v in extra.items() if v}}}
        self.settings = self.settings | changes if self._demo else save_settings(**changes)
        self._take_payments()
        self._refresh()
        self.said.emit("good", "What you pay is saved.")
        return True

    @Slot(str, "QVariantList")
    def setPrice(self, model: str, values) -> None:
        """An empty list goes back to the built-in price."""
        own = dict(self.settings["prices"])
        own.pop(plain(model), None)
        if values:
            try:
                numbers = [float(str(v).replace(",", ".")) for v in values]
                assert len(numbers) == len(COLUMNS) and all(0 <= n < 1e6 for n in numbers)
            except (ValueError, AssertionError):
                self.said.emit("bad", "Fill in all five prices as numbers, in US dollars per million tokens.")
                return
            own[plain(model)] = numbers
        self.settings = self.settings | {"prices": own} if self._demo else save_settings(prices=own)
        self.store.reprice(Prices(own))
        self._refresh()
        self.said.emit("good", "The price is saved and every cost was worked out again.")

    @Slot(QUrl)
    def export(self, url: QUrl) -> None:
        try:
            count = self.store.export(Path(url.toLocalFile()), self.store.names())
            self.said.emit("good", f"{count:,} rows were saved.")
        except OSError:
            self.said.emit("bad", "The file could not be saved. If it is open in another program, close it and try again.")

    @Slot()
    def openFolder(self) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(app_home())))

    # ------------------------------------------------------------ start with Windows

    def _autostart(self) -> bool:
        if sys.platform != "win32":
            return False
        import winreg

        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN) as key:
                return bool(winreg.QueryValueEx(key, "Saygac")[0])
        except OSError:
            return False

    canAutostart = Property(bool, lambda self: bool(getattr(sys, "frozen", False)), constant=True)
    autostart = Property(bool, _autostart, notify=changed)

    @Slot(bool)
    def setAutostart(self, on: bool) -> None:
        import winreg

        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN) as key:
            if on:
                winreg.SetValueEx(key, "Saygac", 0, winreg.REG_SZ, f'"{sys.executable}" --hidden')
            elif self._autostart():
                winreg.DeleteValue(key, "Saygac")
        self._refresh()

    # ------------------------------------------------------------ updates

    updates = Property("QVariantMap", lambda self: updates.summary(self._releases, self.settings["skip"]) | {
        "check": self.settings["check_updates"], "auto": self.settings["auto_download"], "text": self._update_text, "busy": self._busy, "percent": self._percent,
        "canInstall": updates.can_install()}, notify=updatesChanged)

    def _just_updated(self) -> bool:
        """Whether a newer version than last time is running. Before 0.4.0 the version was not kept."""
        before = self.settings["ran"] or ("0.0.0" if self.settings["accepted"] else __version__)
        if self.settings["ran"] != __version__:
            self.settings = save_settings(ran=__version__)
        return updates.number(before) < updates.number(__version__)

    def _tell_updated(self) -> None:
        if self._updated and self.termsAccepted:
            self._updated = False
            self.said.emit("good", f"Updated to version {__version__}.")

    def _look_for_updates(self) -> None:
        if not self._demo and self.termsAccepted and updates.can_install() and self.settings["check_updates"]:
            self.checkUpdates()

    @Slot()
    def checkUpdates(self) -> None:
        if self._busy or self._demo:
            return
        self._busy = "check"
        self.updatesChanged.emit()

        def run() -> None:
            try:
                self._checked.emit(updates.fetch(), "")
            except updates.UpdateError as exc:
                self._checked.emit(None, str(exc))

        threading.Thread(target=run, daemon=True, name="updates").start()

    def _on_checked(self, releases, problem: str) -> None:
        self._busy = ""
        if releases is None:
            self._again.start()
        else:
            self._releases = releases
        newest = updates.summary(self._releases, "")["newest"]
        self._update_text = problem or (f"Version {newest} is available." if newest else "You have the newest version.")
        self.updatesChanged.emit()
        self._download_ahead()

    def _download_ahead(self) -> None:
        """Fetch a new version in the background, so that only the restart is left."""
        found = updates.summary(self._releases, self.settings["skip"])
        if found["announce"] and self.settings["check_updates"] and self.settings["auto_download"]:
            self._download(found["newest"], quiet=True)

    @Slot(bool)
    def setUpdateCheck(self, on: bool) -> None:
        self.settings = save_settings(check_updates=on)
        self.updatesChanged.emit()

    @Slot(bool)
    def setAutoDownload(self, on: bool) -> None:
        self.settings = save_settings(auto_download=on)
        self.updatesChanged.emit()
        self._download_ahead()

    @Slot(str)
    def installVersion(self, version: str) -> None:
        self._download(version, quiet=False)

    def _download(self, version: str, quiet: bool) -> None:
        release = next((r for r in self._releases if r.version == version), None)
        if not release or not updates.can_install() or self._busy:
            return
        self._busy, self._percent, self._quiet = "download", 0, quiet
        self.updatesChanged.emit()

        def run() -> None:
            try:
                self._downloaded.emit(updates.download(release, lambda done, total: self._progress.emit(done * 100 // total if total else 0)), version, "")
            except (updates.UpdateError, OSError) as exc:
                self._downloaded.emit(None, version, str(exc))

        threading.Thread(target=run, daemon=True, name="download").start()

    def _on_progress(self, percent: int) -> None:
        if percent != self._percent:
            self._percent = percent
            self.updatesChanged.emit()

    def _on_downloaded(self, installer, version: str, problem: str) -> None:
        self._busy = ""
        if self._quiet:
            if problem:
                self._again.start()
            else:
                self._update_text = f"Version {version} is downloaded and ready to install."
            self.updatesChanged.emit()
            return
        self.updatesChanged.emit()
        if problem:
            self.said.emit("bad", problem)
            return
        if updates.number(version) < updates.number(__version__):  # do not offer it again at once
            self.settings = save_settings(skip=self._releases[0].version)
        try:
            updates.start_installer(installer)
        except OSError:
            self.said.emit("bad", "The installer could not be started. Nothing was changed.")
            return
        QGuiApplication.quit()

    @Slot()
    def showReleases(self) -> None:
        QDesktopServices.openUrl(QUrl(updates.PAGE))
