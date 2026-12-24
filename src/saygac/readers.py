"""Reads what coding agents already write to this PC. Read only: nothing here changes an agent's files.

Each reader takes a Store and adds responses to it. Prompts, answers and code are never kept.
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

from .store import Response, Store

HOME = Path.home()


def when(text: Any) -> float:
    if isinstance(text, (int, float)):
        return text / 1000
    moment = datetime.fromisoformat(str(text).strip().replace("Z", "+00:00"))
    return (moment if moment.tzinfo else moment.replace(tzinfo=timezone.utc)).timestamp()


def whole(value: Any) -> int:
    return max(0, int(value or 0))


def new_lines(store: Store, path: Path) -> Iterator[tuple[bytes, dict]]:
    """Finished lines added since the last look, with a small memory that is kept per file."""
    size = path.stat().st_size
    offset, memory = store.place(path)
    if size < offset:
        offset, memory = 0, {}  # the file was replaced
    if size == offset:
        return
    with open(path, "rb") as f:
        f.seek(offset)
        for line in f:
            if not line.endswith(b"\n"):
                break  # still being written
            offset += len(line)
            yield line, memory
    store.set_place(path, offset, memory)
    store.commit()  # a file and its place are saved together, and the window never waits long


def parse(line: bytes) -> dict:
    try:
        value = json.loads(line)
        return value if isinstance(value, dict) else {}
    except ValueError:
        return {}


class Claude:
    key, name = "claude", "Claude Code"

    def folders(self) -> list[Path]:
        own = os.environ.get("CLAUDE_CONFIG_DIR")
        roots = [Path(p) for p in own.split(",")] if own else [HOME / ".claude", HOME / ".config" / "claude"]
        return [r / "projects" for r in roots if (r / "projects").is_dir()]

    def read(self, store: Store) -> None:
        for folder in self.folders():
            for path in folder.rglob("*.jsonl"):
                for line, _ in new_lines(store, path):
                    if b'"custom-title"' in line or b'"ai-title"' in line:
                        row = parse(line)
                        title = row.get("customTitle") or row.get("aiTitle")
                        if title and row.get("sessionId"):
                            store.title(self.key, row["sessionId"], title)
                    elif b'"usage"' in line and b'"assistant"' in line:
                        self.response(store, parse(line))

    def response(self, store: Store, row: dict) -> None:
        message = row.get("message")
        if row.get("type") != "assistant" or not isinstance(message, dict):
            return
        use, model = message.get("usage"), message.get("model") or ""
        if not isinstance(use, dict) or model == "<synthetic>" or not row.get("timestamp"):
            return
        written, split = whole(use.get("cache_creation_input_tokens")), use.get("cache_creation") or {}
        hour = min(written, whole(split.get("ephemeral_1h_input_tokens")))
        # one answer is written as several lines that repeat the same numbers, so its id is what counts
        uid = f"{message.get('id') or row.get('uuid')}:{row.get('requestId') or ''}"
        store.add(Response(
            uid=f"claude:{uid}", agent=self.key, session=row.get("sessionId") or "", ts=when(row["timestamp"]), model=model,
            folder=row.get("cwd") or "", branch=row.get("gitBranch") or "", inp=whole(use.get("input_tokens")),
            read=whole(use.get("cache_read_input_tokens")), w5=written - hour, w1=hour, out=whole(use.get("output_tokens")),
            searches=whole((use.get("server_tool_use") or {}).get("web_search_requests")), fast=use.get("speed") == "fast"))


class Codex:
    key, name = "codex", "Codex"

    def folders(self) -> list[Path]:
        root = Path(os.environ.get("CODEX_HOME") or HOME / ".codex")
        return [root / d for d in ("sessions", "archived_sessions") if (root / d).is_dir()]

    def read(self, store: Store) -> None:
        for folder in self.folders():
            for path in folder.rglob("*.jsonl"):
                for line, memory in new_lines(store, path):
                    if b'"session_meta"' in line or b'"turn_context"' in line or b'"token_count"' in line:
                        self.row(store, parse(line), memory)
            index = folder.parent / "session_index.jsonl"
            if index.exists():
                for line, _ in new_lines(store, index):
                    row = parse(line)
                    if row.get("id") and row.get("thread_name"):
                        store.title(self.key, row["id"], row["thread_name"])

    def row(self, store: Store, row: dict, memory: dict) -> None:
        data = row.get("payload") or {}
        if row.get("type") == "session_meta":
            if "session" not in memory:  # a continued session repeats the details of the one before it
                memory |= {"session": data.get("id") or "", "folder": data.get("cwd") or "", "branch": (data.get("git") or {}).get("branch") or ""}
        elif row.get("type") == "turn_context":
            memory |= {"model": data.get("model") or "", "folder": data.get("cwd") or memory.get("folder", "")}
        elif data.get("type") == "token_count" and data.get("info"):
            last, total = data["info"].get("last_token_usage") or {}, data["info"].get("total_token_usage") or {}
            seen = whole(total.get("total_tokens"))
            if not last or seen == memory.get("total"):
                return  # the same numbers are repeated when only the limits changed
            memory["total"] = seen
            read, written = whole(last.get("cached_input_tokens")), whole(last.get("cache_write_input_tokens"))
            store.add(Response(
                uid=f"codex:{row['timestamp']}:{seen}", agent=self.key, session=memory.get("session", ""), ts=when(row["timestamp"]),
                model=memory.get("model", ""), folder=memory.get("folder", ""), branch=memory.get("branch", ""),
                inp=max(0, whole(last.get("input_tokens")) - read - written), read=read, w5=written, out=whole(last.get("output_tokens"))))


def database(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True, timeout=2)


def changed(store: Store, path: Path) -> bool:
    """Whether a database was written to since the last look."""
    stamp = [f.stat().st_mtime_ns for f in (path, path.with_name(path.name + "-wal")) if f.exists()]
    if store.place(path)[1].get("stamp") == stamp:
        return False
    store.set_place(path, 0, {"stamp": stamp})
    return True


class OpenCode:
    key, name = "opencode", "OpenCode"

    def folders(self) -> list[Path]:
        root = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local" / "share") / "opencode"
        return [root / "opencode.db"] if (root / "opencode.db").exists() else []

    def read(self, store: Store) -> None:
        for path in self.folders():
            if not changed(store, path):
                continue
            with closing(database(path)) as db:
                tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")}
                for messages, sessions in (("session_message", "session_v2"), ("message", "session")):
                    if {messages, sessions} <= tables:
                        for sid, title in db.execute(f"SELECT id, title FROM {sessions}"):
                            store.title(self.key, sid, title or "")
                        for mid, sid, ts, folder, data in db.execute(
                                f"SELECT m.id, m.session_id, m.time_created, s.directory, m.data FROM {messages} m JOIN {sessions} s ON s.id = m.session_id"):
                            self.response(store, mid, sid, ts, folder, parse(data))

    def response(self, store: Store, mid: str, sid: str, ts: float, folder: str, data: dict) -> None:
        use = data.get("tokens")
        if not isinstance(use, dict):
            return
        cache, model = use.get("cache") or {}, data.get("model") if isinstance(data.get("model"), dict) else {}
        name = model.get("id") or data.get("modelID") or ""
        # OpenCode works out the cost itself. It writes 0 when it does not know, except for models that are free.
        cost = data.get("cost") or (0.0 if name.endswith("-free") else None)
        store.add(Response(
            uid=f"opencode:{mid}", agent=self.key, session=sid, ts=when(ts), model=name, folder=folder or "", inp=whole(use.get("input")),
            read=whole(cache.get("read")), w5=whole(cache.get("write")), out=whole(use.get("output")) + whole(use.get("reasoning")), given=cost))


class Antigravity:
    """Keeps no token numbers in a form it documents, so only its sessions are listed."""

    key, name = "antigravity", "Antigravity"

    def folders(self) -> list[Path]:
        path = HOME / ".gemini" / "antigravity" / "conversation_summaries.db"
        return [path] if path.exists() else []

    def read(self, store: Store) -> None:
        for path in self.folders():
            if not changed(store, path):
                continue
            with closing(database(path)) as db:
                for sid, title, ts, places in db.execute("SELECT conversation_id, title, last_modified_time, workspace_uris FROM conversation_summaries"):
                    try:
                        moment = when(ts)
                    except ValueError:
                        continue
                    store.title(self.key, sid, title or "")
                    store.add(Response(uid=f"antigravity:{sid}", agent=self.key, session=sid, ts=moment, model="", folder=self.place(places)))

    @staticmethod
    def place(text: str) -> str:
        from urllib.parse import unquote, urlparse

        try:
            listed = json.loads(text)
        except (ValueError, TypeError):
            listed = [text]
        first = next((str(p) for p in (listed if isinstance(listed, list) else [listed]) if p), "")
        return unquote(urlparse(first).path).lstrip("/") if first.startswith("file:") else first


AGENTS = (Claude(), Codex(), OpenCode(), Antigravity())
NAMES = {a.key: a.name for a in AGENTS}


def read_all(store: Store, off: list[str]) -> dict[str, str]:
    """One look at every agent. A problem with one never stops the others."""
    problems = {}
    for agent in AGENTS:
        if agent.key in off:
            continue
        try:
            agent.read(store)
            store.commit()
        except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, AttributeError) as exc:
            store.undo()
            problems[agent.key] = type(exc).__name__
    return problems
