"""The usage log: one row per response of an agent, and the task each one belongs to.

Every response belongs to exactly one task. All screens add up the same rows, so their numbers always agree.
"""
from __future__ import annotations

import csv
import json
import re
import sqlite3
import time
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from .prices import Prices

PAUSE = 300  # a longer gap between two responses counts as a break of this many seconds
MAIN = {"", "HEAD", "main", "master", "develop", "dev", "trunk"}

SCHEMA = """
CREATE TABLE IF NOT EXISTS responses (
  uid TEXT PRIMARY KEY, agent TEXT, session TEXT, ts REAL, model TEXT, project TEXT, branch TEXT,
  inp INTEGER, read INTEGER, w5 INTEGER, w1 INTEGER, out INTEGER, searches INTEGER, fast INTEGER, given REAL, cost REAL, task TEXT);
CREATE INDEX IF NOT EXISTS by_time ON responses (ts);
CREATE INDEX IF NOT EXISTS by_task ON responses (task, ts);
CREATE INDEX IF NOT EXISTS by_session ON responses (agent, session, ts);
CREATE TABLE IF NOT EXISTS sessions (agent TEXT, id TEXT, title TEXT, task TEXT, PRIMARY KEY (agent, id));
CREATE TABLE IF NOT EXISTS tasks (key TEXT PRIMARY KEY, name TEXT, project TEXT, start REAL, stop REAL, into_task TEXT);
CREATE TABLE IF NOT EXISTS places (path TEXT PRIMARY KEY, offset INTEGER, memory TEXT);
"""


@dataclass
class Response:
    uid: str
    agent: str
    session: str
    ts: float
    model: str
    folder: str = ""
    branch: str = ""
    inp: int = 0
    read: int = 0
    w5: int = 0
    w1: int = 0
    out: int = 0
    searches: int = 0
    fast: bool = False
    given: float | None = None  # the cost, when the agent worked it out itself


@lru_cache(maxsize=4096)
def project_of(folder: str) -> str:
    """The repository a folder is in, else the folder. Worktrees count as their repository."""
    path = folder.replace("\\", "/").rstrip("/")
    if not path or "/scratch-workspaces/" in path:
        return ""
    path = re.split(r"/\.(?:claude|codex)/worktrees/", path)[0]
    if re.match(r"^[a-z]:", path):
        path = path[0].upper() + path[1:]
    here = Path(path)
    for place in (here, *here.parents):
        try:
            if place != Path.home() and (place / ".git").exists():
                return place.as_posix()
        except OSError:
            break
    return path


class Store:
    def __init__(self, path: Path | str, prices: Prices):
        if path != ":memory:":
            Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=15, check_same_thread=False)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA journal_mode = WAL")
        self.db.executescript(SCHEMA)
        self.prices = prices
        self.sums: dict[tuple, list[sqlite3.Row]] = {}  # answers of ask(), good until the log changes
        self._seen = None
        self.led = False  # True: another connection reads the logs and adds up, and take() brings its answers
        self.load_rules()

    # ------------------------------------------------------------ writing

    def commit(self) -> None:
        self.db.commit()

    def undo(self) -> None:
        self.db.rollback()

    def place(self, path: Path) -> tuple[int, dict]:
        row = self.db.execute("SELECT offset, memory FROM places WHERE path = ?", (str(path),)).fetchone()
        return (row[0], json.loads(row[1])) if row else (0, {})

    def set_place(self, path: Path, offset: int, memory: dict) -> None:
        self.db.execute("INSERT OR REPLACE INTO places VALUES (?, ?, ?)", (str(path), offset, json.dumps(memory)))

    def title(self, agent: str, session: str, title: str) -> None:
        title = " ".join(title.split())[:160]
        self.db.execute("INSERT INTO sessions (agent, id, title) VALUES (?, ?, ?) ON CONFLICT DO UPDATE SET title = excluded.title "
                        "WHERE title IS NOT excluded.title", (agent, session, title))

    def add(self, r: Response) -> None:
        project = project_of(r.folder)
        cost = r.given if r.given is not None else self.prices.cost(r.model, r.inp, r.read, r.w5, r.w1, r.out, r.searches, r.fast, r.ts) if r.model else None
        task = self.task_for(r.agent, r.session, r.ts, project, r.branch)
        # a response seen again only replaces the row when it has grown or moved on
        self.db.execute("INSERT INTO responses VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?) ON CONFLICT DO UPDATE SET ts = excluded.ts, inp = excluded.inp, "
                        "read = excluded.read, w5 = excluded.w5, w1 = excluded.w1, out = excluded.out, given = excluded.given, cost = excluded.cost, "
                        "task = excluded.task WHERE excluded.out > out OR (excluded.out = out AND excluded.model = '' AND excluded.ts > ts)",
                        (r.uid, r.agent, r.session, r.ts, r.model, project, r.branch, r.inp, r.read, r.w5, r.w1, r.out, r.searches, int(r.fast),
                         r.given, cost, task))
        self.db.execute("INSERT OR IGNORE INTO sessions (agent, id, title) VALUES (?, ?, '')", (r.agent, r.session))

    def forget(self, uid: str) -> None:
        self.db.execute("DELETE FROM responses WHERE uid = ?", (uid,))

    def reprice(self, prices: Prices) -> None:
        self.prices = prices
        rows = self.db.execute("SELECT uid, model, inp, read, w5, w1, out, searches, fast, ts FROM responses WHERE given IS NULL AND model != ''").fetchall()
        self.db.executemany("UPDATE responses SET cost = ? WHERE uid = ?", [(prices.cost(*tuple(r)[1:8], bool(r[8]), r[9]), r[0]) for r in rows])
        self.commit()

    # ------------------------------------------------------------ tasks

    def load_rules(self) -> None:
        rows = self.db.execute("SELECT * FROM tasks").fetchall()
        self.timed = sorted((r for r in rows if r["start"] is not None), key=lambda r: -r["start"])
        self.into = {r["key"]: r["into_task"] for r in rows if r["into_task"]}
        self.moved = {(r[0], r[1]): r[2] for r in self.db.execute("SELECT agent, id, task FROM sessions WHERE task IS NOT NULL")}

    def task_for(self, agent: str, session: str, ts: float, project: str, branch: str) -> str:
        """In this order: moved by hand, a task that was running, the branch, the session itself."""
        key = self.moved.get((agent, session))
        if not key:
            key = next((t["key"] for t in self.timed if t["start"] <= ts <= (t["stop"] or 9e12) and t["project"] in ("", project)), None)
        if not key:
            key = f"session|{agent}|{session}" if branch in MAIN else f"branch|{project}|{branch}"
        for _ in range(50):
            if key not in self.into:
                break
            key = self.into[key]
        return key

    def assign(self) -> None:
        """Work out the task of every response again, after a rule changed."""
        self.load_rules()
        rows = self.db.execute("SELECT uid, task, agent, session, ts, project, branch FROM responses").fetchall()
        new = [(key, r[0]) for r in rows if (key := self.task_for(*tuple(r)[2:])) != r[1]]
        self.db.executemany("UPDATE responses SET task = ? WHERE uid = ?", new)
        self.commit()

    def _task(self, key: str, **values: Any) -> None:
        self.db.execute("INSERT OR IGNORE INTO tasks (key) VALUES (?)", (key,))
        for column, value in values.items():
            self.db.execute(f"UPDATE tasks SET {column} = ? WHERE key = ?", (value, key))

    def rename(self, key: str, name: str) -> None:
        self._task(key, name=" ".join(name.split())[:160] or None)
        self.commit()

    def start(self, name: str, project: str, now: float | None = None) -> str:
        now = now or time.time()
        self.stop(now)
        key = f"timed|{now:.3f}"
        self._task(key, name=" ".join(name.split())[:160], project=project, start=now)
        self.assign()
        return key

    def stop(self, now: float | None = None) -> None:
        self.db.execute("UPDATE tasks SET stop = ? WHERE start IS NOT NULL AND stop IS NULL", (now or time.time(),))
        self.assign()

    def running(self) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM tasks WHERE start IS NOT NULL AND stop IS NULL").fetchone()

    def move(self, agent: str, session: str, key: str | None) -> None:
        self.db.execute("UPDATE sessions SET task = ? WHERE agent = ? AND id = ?", (key, agent, session))
        self.assign()

    def merge(self, key: str, into: str) -> None:
        if key != into:
            self._task(key, into_task=into)
            self._task(into, into_task=None)
            self.assign()

    def split(self, key: str) -> None:
        """Undo everything that was put into this task by hand."""
        self.db.execute("UPDATE tasks SET into_task = NULL WHERE into_task = ?", (key,))
        self.db.execute("UPDATE sessions SET task = NULL WHERE task = ?", (key,))
        self.assign()

    def remove(self, key: str) -> None:
        """Remove a timed task. Its responses go back to where they would have been."""
        self.db.execute("DELETE FROM tasks WHERE key = ?", (key,))
        self.split(key)

    # ------------------------------------------------------------ reading

    def version(self) -> tuple[int, int]:
        """Differs after every write, by this connection or by another one. When led, the other one's writes wait for take()."""
        return self.db.total_changes, 0 if self.led else self.db.execute("PRAGMA data_version").fetchone()[0]

    def ask(self, sql: str, args: tuple = ()) -> list[sqlite3.Row]:
        """Adding up a long log takes a while and several screens need the same sums, so an answer is kept until the log changes."""
        if self._seen != (now := self.version()):
            self._seen, self.sums = now, {}
        if (sql, args) not in self.sums:
            self.sums[sql, args] = self.db.execute(sql, args).fetchall()
        return self.sums[sql, args]

    def take(self, sums: dict[tuple, list[sqlite3.Row]]) -> None:
        """Use the answers another connection to the same log has just worked out."""
        self._seen, self.sums = self.version(), sums

    def groups(self, by: str, since: float = 0, where: str = "1", args: tuple = ()) -> list[sqlite3.Row]:
        """Add up responses. `by` and `where` are written in this program, never by a person."""
        part = f"PARTITION BY {by}" if by else ""
        return self.ask(f"""
            WITH r AS (SELECT *, min(coalesce(ts - lag(ts) OVER ({part} ORDER BY ts), 0), {PAUSE}) AS gap FROM responses WHERE ts >= ? AND {where})
            SELECT {by + ',' if by else ''} count(*) AS n, count(DISTINCT agent || session) AS sessions, sum(inp) AS inp, sum(read) AS read, sum(w5 + w1) AS written,
              sum(out) AS out, sum(inp + read + w5 + w1 + out) AS tokens, sum(cost) AS cost, min(ts) AS first, max(ts) AS last, sum(gap) AS active,
              sum(cost IS NULL AND inp + read + w5 + w1 + out > 0) AS unpriced, sum(model = '') AS unrecorded,
              group_concat(DISTINCT agent) AS agents, group_concat(DISTINCT project) AS projects, group_concat(DISTINCT model) AS models
            FROM r {'GROUP BY ' + by if by else ''} ORDER BY last DESC""", (since, *args))

    def names(self) -> dict[str, str]:
        """The name of every task that was named, and of every session, by task key."""
        found = {f"session|{r[0]}|{r[1]}": r[2] for r in self.db.execute("SELECT agent, id, title FROM sessions") if r[2]}
        return found | {r[0]: r[1] for r in self.db.execute("SELECT key, name FROM tasks") if r[1]}

    def export(self, path: Path, names: dict[str, str]) -> int:
        rows = self.db.execute("SELECT * FROM responses ORDER BY ts").fetchall()
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            out = csv.writer(f)
            out.writerow(["time", "agent", "model", "project", "branch", "task", "session", "input", "cache_read", "cache_write_5m", "cache_write_1h", "output", "usd"])
            for r in rows:
                # a name that starts like a formula would be run by Excel
                cells = [time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["ts"])), r["agent"], r["model"], r["project"], r["branch"],
                         names.get(r["task"]) or r["task"].rsplit("|", 1)[-1], r["session"]]
                out.writerow([("'" + c if c[:1] in "=+-@" else c) for c in map(str, cells)]
                             + [r["inp"], r["read"], r["w5"], r["w1"], r["out"], "" if r["cost"] is None else round(r["cost"], 6)])
        return len(rows)
