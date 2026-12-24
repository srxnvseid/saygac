"""Reads what coding agents already write to this PC. Read only: nothing here changes an agent's files.

Each reader takes a Store and adds responses to it. Prompts, answers and code are never kept.
"""
from __future__ import annotations

import json
import os
import re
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


class Copilot:
    """The command line and the agent in VS Code. Its bill is in credits of one cent, which it writes next to the tokens."""

    key, name = "copilot", "GitHub Copilot"

    def folders(self) -> list[Path]:
        path = Path(os.environ.get("COPILOT_HOME") or HOME / ".copilot") / "session-state"
        return [path] if path.is_dir() else []

    def read(self, store: Store) -> None:
        for folder in self.folders():
            for path in folder.glob("*/events*.jsonl"):
                about = None
                for line, memory in new_lines(store, path):
                    if about is None:
                        about = self.about(path.with_name("workspace.yaml"))
                        if about.get("name"):
                            store.title(self.key, path.parent.name, about["name"])
                    if b'"session.start"' in line or b'"session.resume"' in line:
                        place = (parse(line).get("data") or {}).get("context") or {}
                        memory |= {"folder": place.get("cwd") or memory.get("folder", ""), "branch": place.get("branch") or memory.get("branch", "")}
                    elif b'"session.usage_record"' in line:
                        self.record(store, parse(line), memory, path.parent.name, about)
                    elif b'"session.shutdown"' in line:
                        self.shutdown(store, parse(line), memory, path.parent.name, about)

    @staticmethod
    def about(path: Path) -> dict[str, str]:
        """The simple `name: value` lines of a small settings file."""
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except OSError:
            return {}
        pairs = (line.split(": ", 1) for line in lines if ": " in line and not line.startswith(" "))
        return {k: v.strip().strip("\"'") for k, v in pairs if v.strip() not in ("|", ">", "|-", ">-")}

    def record(self, store: Store, row: dict, memory: dict, session: str, about: dict) -> None:
        use = (row.get("data") or {}).get("usage") or {}
        if row.get("type") != "session.usage_record" or not use:
            return
        memory["records"] = True
        made = use.get("accounting") or {}  # a copied session repeats the records of the first one
        uid = f"{made.get('sourceSessionId') or session}:{made['sequence']}" if "sequence" in made else row["id"]
        self.add(store, uid, row, memory, session, about, use.get("model"), use, (use.get("copilotUsage") or {}).get("totalNanoAiu"))

    def shutdown(self, store: Store, row: dict, memory: dict, session: str, about: dict) -> None:
        """Older versions only write a total at the end, and it goes on growing when the session is continued."""
        if row.get("type") != "session.shutdown" or memory.get("records"):
            return
        seen = memory.setdefault("seen", {})
        for model, total in ((row.get("data") or {}).get("modelMetrics") or {}).items():
            now = {k: whole(v) for k, v in (total.get("usage") or {}).items()} | {"credits": whole(total.get("totalNanoAiu"))}
            new = {k: max(0, v - seen.get(model, {}).get(k, 0)) for k, v in now.items()}
            seen[model] = now
            self.add(store, f"{row['id']}:{model}", row, memory, session, about, model, new, new["credits"])

    def add(self, store: Store, uid: str, row: dict, memory: dict, session: str, about: dict, model: str, use: dict, credits: float | None) -> None:
        read, written = whole(use.get("cacheReadTokens")), whole(use.get("cacheWriteTokens"))
        whole_input, out = whole(use.get("inputTokens")), whole(use.get("outputTokens"))
        if whole_input + out:
            store.add(Response(
                uid=f"copilot:{uid}", agent=self.key, session=session, ts=when(row["timestamp"]), model=model or "",
                folder=memory.get("folder") or about.get("cwd", ""), branch=memory.get("branch") or about.get("branch", ""),
                inp=max(0, whole_input - read - written), read=read, w5=written, out=out, given=credits / 1e11 if credits else None))


class Gemini:
    key, name = "gemini", "Gemini CLI"

    def folders(self) -> list[Path]:
        path = Path(os.environ.get("GEMINI_CLI_HOME") or HOME) / ".gemini" / "tmp"
        return [path] if path.is_dir() else []

    def read(self, store: Store) -> None:
        for root in self.folders():
            for path in root.glob("*/chats/**/session-*.json*"):
                if path.suffix == ".jsonl":
                    for line, memory in new_lines(store, path):
                        row = parse(line)
                        if row.get("sessionId") and row.get("startTime"):
                            memory["session"] = row["sessionId"]
                        self.title(store, memory.get("session"), row.get("$set") if isinstance(row.get("$set"), dict) else row)
                        self.response(store, row, memory.get("session"), root, path)
                elif path.suffix == ".json" and changed(store, path):  # up to version 0.38, one document that is written again each time
                    data = parse(path.read_bytes())
                    self.title(store, data.get("sessionId"), data)
                    for row in data.get("messages") or []:
                        self.response(store, row, data.get("sessionId"), root, path)

    def title(self, store: Store, session: str | None, row: dict) -> None:
        if session and isinstance(row.get("summary"), str) and row["summary"]:
            store.title(self.key, session, row["summary"])

    def response(self, store: Store, row: dict, session: str | None, root: Path, path: Path) -> None:
        use = row.get("tokens")
        if row.get("type") != "gemini" or not isinstance(use, dict) or not session or not row.get("timestamp"):
            return
        prompt, read = whole(use.get("input")) + whole(use.get("tool")), whole(use.get("cached"))
        out = whole(use.get("output")) + whole(use.get("thoughts"))
        if prompt + out:
            store.add(Response(uid=f"gemini:{session}:{row.get('id')}", agent=self.key, session=session, ts=when(row["timestamp"]), model=row.get("model") or "",
                               folder=self.place(root / path.relative_to(root).parts[0]), inp=max(0, prompt - read), read=read, out=out))

    @staticmethod
    def place(folder: Path) -> str:
        try:
            return (folder / ".project_root").read_text(encoding="utf-8").strip()
        except OSError:
            return ""


class Qwen:
    key, name = "qwen", "Qwen Code"

    def folders(self) -> list[Path]:
        path = HOME / ".qwen" / "projects"
        return [path] if path.is_dir() else []

    def read(self, store: Store) -> None:
        for folder in self.folders():
            for path in folder.glob("*/chats/*.jsonl"):
                for line, _ in new_lines(store, path):
                    if b'"custom_title"' in line:
                        row = parse(line)
                        title = (row.get("systemPayload") or {}).get("customTitle")
                        if title and row.get("sessionId"):
                            store.title(self.key, row["sessionId"], title)
                    elif b'"usageMetadata"' in line:
                        self.response(store, parse(line))

    def response(self, store: Store, row: dict) -> None:
        use = row.get("usageMetadata")
        if row.get("type") != "assistant" or not isinstance(use, dict) or not row.get("timestamp"):
            return
        prompt, out, thought = (whole(use.get(k)) for k in ("promptTokenCount", "candidatesTokenCount", "thoughtsTokenCount"))
        rest = whole(use.get("totalTokenCount")) - prompt
        if out <= rest <= out + thought:
            out = rest  # some models count thinking inside the answer and some beside it; the total tells which
        read = min(prompt, whole(use.get("cachedContentTokenCount")))
        if prompt + out:
            store.add(Response(uid=f"qwen:{row.get('sessionId')}:{row.get('uuid')}", agent=self.key, session=row.get("sessionId") or "", ts=when(row["timestamp"]),
                               model=row.get("model") or "", folder=row.get("cwd") or "", branch=row.get("gitBranch") or "", inp=prompt - read, read=read, out=out))


class Cline:
    """An extension of VS Code. Roo Code and Kilo Code began as copies of it and keep the same files."""

    key, name, extension = "cline", "Cline", "saoudrizwan.claude-dev"
    EDITORS = ("Code", "Code - Insiders", "VSCodium", "Cursor", "Windsurf")

    def folders(self) -> list[Path]:
        roaming = Path(os.environ.get("APPDATA") or HOME / "AppData" / "Roaming")
        places = [roaming / e / "User" / "globalStorage" / self.extension / "tasks" for e in self.EDITORS]
        if self.key == "cline":
            places.append(HOME / ".cline" / "data" / "tasks")
        return [p for p in places if p.is_dir()]

    def read(self, store: Store) -> None:
        for folder in self.folders():
            for path in folder.glob("*/ui_messages.json"):
                if changed(store, path):
                    self.task(store, path)

    def task(self, store: Store, path: Path) -> None:
        try:
            rows = json.loads(path.read_bytes())
        except ValueError:
            return  # still being written, and it changes again when that is done
        about = None
        for row in rows if isinstance(rows, list) else []:
            if not isinstance(row, dict) or row.get("say") != "api_req_started" or not row.get("ts"):
                continue
            use = parse((row.get("text") or "").encode())
            inp, out, read, written = (whole(use.get(k)) for k in ("tokensIn", "tokensOut", "cacheReads", "cacheWrites"))
            if not inp + out:
                continue  # a request that has not been answered yet
            if use.get("apiProtocol") == "openai":
                inp = max(0, inp - read - written)  # here the cache is counted inside the input
            about = about or self.about(path.with_name("api_conversation_history.json"))
            store.add(Response(uid=f"{self.key}:{path.parent.name}:{row['ts']}", agent=self.key, session=path.parent.name, ts=when(row["ts"]),
                               model=(row.get("modelInfo") or {}).get("modelId") or about[0], folder=about[1], inp=inp, read=read, w5=written, out=out,
                               given=use.get("cost") or None))

    @staticmethod
    def about(path: Path) -> tuple[str, str]:
        """The model and the folder, which are only written inside the first message. Nothing else of it is used."""
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read(3_000_000)
        except OSError:
            return "unknown", ""
        model, folder = re.search(r"<model>([^<\\]+)</model>", text), re.search(r"Current (?:Workspace|Working) Directory \(([^)\n]+)\)", text)
        return model[1] if model else "unknown", folder[1].replace("\\\\", "\\") if folder else ""


class Roo(Cline):
    key, name, extension = "roo", "Roo Code", "rooveterinaryinc.roo-cline"


class Pi:
    key, name = "pi", "Pi"

    def folders(self) -> list[Path]:
        path = Path(os.environ.get("PI_CODING_AGENT_DIR") or HOME / ".pi" / "agent") / "sessions"
        return [path] if path.is_dir() else []

    def read(self, store: Store) -> None:
        for folder in self.folders():
            for path in folder.rglob("*.jsonl"):
                for line, memory in new_lines(store, path):
                    if b'"usage"' in line or b'"session"' in line or b'"session_info"' in line:
                        self.row(store, parse(line), memory)

    def row(self, store: Store, row: dict, memory: dict) -> None:
        if row.get("type") == "session":
            memory |= {"session": row.get("id") or "", "folder": row.get("cwd") or ""}
        elif row.get("type") == "session_info" and row.get("name") and memory.get("session"):
            store.title(self.key, memory["session"], row["name"])
        message = row.get("message")
        if row.get("type") != "message" or not isinstance(message, dict) or message.get("role") != "assistant" or not message.get("usage"):
            return
        use = message["usage"]
        # a fork copies the messages before it, with their ids and times
        store.add(Response(uid=f"pi:{message.get('responseId') or row.get('id')}:{row['timestamp']}", agent=self.key, session=memory.get("session", ""),
                           ts=when(row["timestamp"]), model=message.get("model") or "", folder=memory.get("folder", ""), inp=whole(use.get("input")),
                           read=whole(use.get("cacheRead")), w5=whole(use.get("cacheWrite")), out=whole(use.get("output")),
                           given=(use.get("cost") or {}).get("total") or None))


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
            self.data(store, path)

    def data(self, store: Store, path: Path) -> None:
        if changed(store, path):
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
            uid=f"{self.key}:{mid}", agent=self.key, session=sid, ts=when(ts), model=name, folder=folder or "", inp=whole(use.get("input")),
            read=whole(cache.get("read")), w5=whole(cache.get("write")), out=whole(use.get("output")) + whole(use.get("reasoning")), given=cost))


class Kilo(OpenCode, Cline):
    """First a copy of Cline, now built on OpenCode. Both kinds of files are read."""

    key, name, extension = "kilo", "Kilo Code", "kilocode.kilo-code"

    def folders(self) -> list[Path]:
        root = Path(os.environ.get("XDG_DATA_HOME") or HOME / ".local" / "share") / "kilo"
        return Cline.folders(self) + sorted(root.glob("kilo*.db"))

    def read(self, store: Store) -> None:
        for place in self.folders():
            if place.is_dir():
                for path in place.glob("*/ui_messages.json"):
                    if changed(store, path):
                        self.task(store, path)
            else:
                self.data(store, place)


class Goose:
    """Versions from 1.42 on, which write one row for each answer."""

    key, name = "goose", "Goose"

    def folders(self) -> list[Path]:
        own = os.environ.get("GOOSE_PATH_ROOT")
        roaming = Path(os.environ.get("APPDATA") or HOME / "AppData" / "Roaming")
        path = (Path(own) / "data" if own else roaming / "Block" / "goose") / "sessions" / "sessions.db"
        return [path] if path.exists() else []

    def read(self, store: Store) -> None:
        for path in self.folders():
            if not changed(store, path):
                continue
            with closing(database(path)) as db:
                if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'usage_ledger'").fetchone():
                    continue
                for uid, sid, title, folder, ts, model, inp, out, read, written, cost in db.execute(
                        "SELECT u.id, s.id, s.name, s.working_dir, u.created_timestamp, u.model, u.input_tokens, u.output_tokens, u.cache_read_tokens, "
                        "u.cache_write_tokens, u.cost FROM usage_ledger u JOIN sessions s ON s.id = u.session_id"):
                    store.title(self.key, sid, title or "")
                    store.add(Response(uid=f"goose:{sid}:{uid}", agent=self.key, session=sid, ts=float(ts), model=model or "unknown", folder=folder or "",
                                       inp=max(0, whole(inp) - whole(read) - whole(written)), read=whole(read), w5=whole(written), out=whole(out), given=cost or None))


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


AGENTS = (Claude(), Codex(), Copilot(), OpenCode(), Gemini(), Cline(), Roo(), Kilo(), Qwen(), Goose(), Pi(), Antigravity())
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
