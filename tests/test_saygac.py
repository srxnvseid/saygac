import hashlib
import io
import json
import sqlite3
import time

import pytest

from saygac import demo, readers, updates
from saygac.prices import TABLE, Prices
from saygac.store import Response, Store, project_of
from saygac.views import Views


@pytest.fixture
def store():
    return Store(":memory:", Prices())


def add(store, uid, session="s", ts=1000.0, agent="claude", folder="C:/nowhere/app", branch="main", model="claude-opus-5-6", **numbers):
    store.add(Response(uid, agent, session, ts, model, folder, branch, **({"inp": 1_000_000} | numbers)))


def tasks(store):
    return {r["task"]: r["cost"] for r in store.groups("task")}


# ---------------------------------------------------------------- prices

def test_cost_uses_every_kind_of_token():
    assert Prices().cost("claude-opus-5-6", 1_000_000, 1_000_000, 1_000_000, 1_000_000, 1_000_000) == pytest.approx(4 + 0.2 + 5 + 8 + 20)
    assert Prices().cost("claude-opus-5-6", 0, 0, 0, 0, 1_000_000, fast=True) == pytest.approx(40)
    assert Prices().cost("claude-opus-5-6", 0, 0, 0, 0, 0, searches=3) == pytest.approx(0.03)


def test_long_prompts_cost_more():
    assert Prices().cost("gpt-6.1-sol", 300_000, 0, 0, 0, 1_000_000) == pytest.approx(0.3 * 4 + 15)
    assert Prices().cost("gpt-6.1-sol", 200_000, 0, 0, 0, 1_000_000) == pytest.approx(0.2 * 2 + 10)
    assert Prices().cost("claude-haiku-5-5", 60_000, 60_000, 0, 0, 0) == pytest.approx((60_000 * 0.5 + 60_000 * 0.05) / 1e6)


def test_names_and_unknown_models():
    assert Prices().rates("anthropic/claude-haiku-4-5-20251001") == TABLE["models"]["claude-haiku-4-5"]
    assert Prices().cost("claude-opus-9", 5, 5, 5, 5, 5) is None
    assert Prices({"claude-opus-9": [1, 1, 1, 1, 1]}).cost("claude-opus-9", 1_000_000, 0, 0, 0, 0) == 1
    assert all(len(r) == 5 for r in TABLE["models"].values())


# ---------------------------------------------------------------- tasks

def test_a_branch_is_one_task_across_agents(store):
    add(store, "1", "a", branch="feature/x")
    add(store, "2", "b", agent="codex", model="gpt-6.1-sol", branch="feature/x")
    add(store, "3", "c")
    assert set(tasks(store)) == {"branch|C:/nowhere/app|feature/x", "session|claude|c"}


def test_every_rule_keeps_the_total(store):
    for i in range(30):
        add(store, str(i), f"s{i % 5}", ts=1000 + i, branch="feature/x" if i % 5 == 0 else "main", out=i)
    total = store.groups("")[0]["cost"]

    def same():
        assert sum(tasks(store).values()) == pytest.approx(total)
        assert sum(r["cost"] for r in store.groups("agent, session, task")) == pytest.approx(total)

    same()
    key = store.start("Timed", "", now=1010)
    store.stop(now=1020)
    same()
    assert store.groups("task", 0, "task = ?", (key,))[0]["n"] == 11
    store.move("claude", "s1", key)
    store.merge("session|claude|s2", "session|claude|s3")
    same()
    assert "session|claude|s2" not in tasks(store) and "session|claude|s1" not in tasks(store)
    store.remove(key)
    store.split("session|claude|s3")
    same()
    assert set(tasks(store)) == {"branch|C:/nowhere/app|feature/x", *(f"session|claude|s{i}" for i in range(1, 5))}


def test_merging_back_and_forth_never_loops(store):
    add(store, "1", "a")
    add(store, "2", "b")
    store.merge("session|claude|a", "session|claude|b")
    store.merge("session|claude|b", "session|claude|a")
    assert set(tasks(store)) == {"session|claude|a"}


def test_a_timed_task_only_takes_its_folder(store):
    key = store.start("Shop", "C:/nowhere/app", now=900)
    add(store, "1", "a")
    add(store, "2", "b", folder="C:/nowhere/other")
    assert set(tasks(store)) == {key, "session|claude|b"}


def test_repeated_lines_count_once_and_the_longest_wins(store):
    add(store, "1", out=5)
    add(store, "1", out=9)
    add(store, "1", out=2)
    row = store.groups("")[0]
    assert (row["n"], row["out"], row["inp"]) == (1, 9, 1_000_000)


def test_active_time_leaves_out_breaks(store):
    for i, ts in enumerate((0, 60, 90, 90 + 7200)):
        add(store, str(i), ts=ts)
    assert store.groups("")[0]["active"] == 60 + 30 + 300


def test_own_price_changes_old_costs_but_not_reported_ones(store):
    add(store, "1", model="new-model")
    add(store, "2", model="other", given=0.5)
    assert store.groups("")[0]["unpriced"] == 1
    store.reprice(Prices({"new-model": [3, 0, 0, 0, 0]}))
    assert store.groups("")[0]["cost"] == pytest.approx(3.5)


def test_worktrees_belong_to_their_repository(tmp_path):
    (tmp_path / "app" / ".git").mkdir(parents=True)
    root = (tmp_path / "app").as_posix()
    assert project_of(str(tmp_path / "app" / "src")) == root
    assert project_of(str(tmp_path / "app" / ".claude" / "worktrees" / "x")) == root
    assert project_of("") == ""


# ---------------------------------------------------------------- readers

def lines(path, rows, end="\n"):
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8", newline="") as f:
        f.write("\n".join(json.dumps(r) for r in rows) + end)


def claude_row(mid, out=10, **more):
    return {"type": "assistant", "sessionId": "s", "requestId": "r", "timestamp": "2026-12-01T10:00:00.000Z", "cwd": "C:/nowhere/app", "gitBranch": "main",
            "message": {"id": mid, "model": "claude-opus-5-6", "content": [{"type": "text", "text": "SECRET ANSWER"}],
                        "usage": {"input_tokens": 1, "cache_read_input_tokens": 2, "cache_creation_input_tokens": 30, "output_tokens": out,
                                  "cache_creation": {"ephemeral_1h_input_tokens": 20, "ephemeral_5m_input_tokens": 10}}}} | more


def test_claude(store, tmp_path, monkeypatch):
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path))
    path = tmp_path / "projects" / "p" / "s.jsonl"
    lines(path, [{"type": "user", "message": {"content": "SECRET PROMPT"}}, claude_row("m1"), claude_row("m1"), {"type": "custom-title", "customTitle": "Login", "sessionId": "s"}])
    lines(path, [claude_row("m2")], end="")  # still being written
    readers.Claude().read(store)
    row = store.db.execute("SELECT inp, read, w5, w1, out FROM responses").fetchall()
    assert [tuple(r) for r in row] == [(1, 2, 10, 20, 10)]
    lines(path, [], end="\n")
    readers.Claude().read(store)
    assert store.groups("")[0]["n"] == 2
    assert store.names()["session|claude|s"] == "Login"
    assert "SECRET" not in "\n".join(store.db.iterdump())


def test_codex(store, tmp_path, monkeypatch):
    monkeypatch.setenv("CODEX_HOME", str(tmp_path))

    def count(total, **last):
        use = {"input_tokens": 100, "cached_input_tokens": 60, "output_tokens": 7, "reasoning_output_tokens": 5} | last
        return {"type": "event_msg", "timestamp": f"2026-12-01T10:00:{total % 60:02}Z", "payload": {"type": "token_count", "info": {"last_token_usage": use, "total_token_usage": {"total_tokens": total}}}}

    path = tmp_path / "sessions" / "2026" / "a.jsonl"
    lines(path, [{"type": "session_meta", "payload": {"id": "c1", "cwd": "C:/nowhere/app", "git": {"branch": "feature/y"}}},
                 {"type": "turn_context", "payload": {"model": "gpt-6.1-sol", "cwd": "C:/nowhere/app"}}, count(107), count(107),
                 {"type": "event_msg", "payload": {"type": "token_count", "info": None}}])
    readers.Codex().read(store)
    lines(path, [count(214)])  # the model and folder are remembered between two looks
    lines(tmp_path / "session_index.jsonl", [{"id": "c1", "thread_name": "Fix it"}])
    readers.Codex().read(store)
    row = store.groups("model")[0]
    assert (row["model"], row["n"], row["inp"], row["read"], row["out"]) == ("gpt-6.1-sol", 2, 80, 120, 14)
    assert list(tasks(store)) == ["branch|C:/nowhere/app|feature/y"] and store.names()["session|codex|c1"] == "Fix it"


@pytest.mark.parametrize("new", [True, False])
def test_opencode(store, tmp_path, monkeypatch, new):
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    (tmp_path / "opencode").mkdir()
    messages, sessions = ("session_message", "session_v2") if new else ("message", "session")
    db = sqlite3.connect(tmp_path / "opencode" / "opencode.db")
    db.execute(f"CREATE TABLE {sessions} (id, title, directory)")
    db.execute(f"CREATE TABLE {messages} (id, session_id, time_created, data)")
    db.execute(f"INSERT INTO {sessions} VALUES ('o1', 'Docs', 'C:/nowhere/docs')")
    use = {"tokens": {"input": 10, "output": 5, "reasoning": 3, "cache": {"read": 100, "write": 0}}, "cost": 0}
    for mid, data in (("a", use | {"model": {"id": "x-free"}}), ("b", use | {"modelID": "claude-opus-5-6"}), ("c", {"role": "user"}), ("d", use | {"modelID": "y", "cost": 0.25})):
        db.execute(f"INSERT INTO {messages} VALUES (?, 'o1', 1796119200000, ?)", (mid, json.dumps(data)))
    db.commit()
    db.close()
    readers.OpenCode().read(store)
    row = store.groups("")[0]
    assert (row["n"], row["out"], row["unpriced"]) == (3, 24, 0)
    assert row["cost"] == pytest.approx(0.25 + (10 * 4 + 100 * 0.2 + 8 * 20) / 1e6)


def test_a_broken_agent_does_not_stop_the_others(store, monkeypatch):
    class Broken:
        key = "broken"

        def read(self, store):
            raise ValueError

    class Fine:
        key = "fine"

        def read(self, store):
            add(store, "1")

    monkeypatch.setattr(readers, "AGENTS", (Broken(), Fine()))
    assert readers.read_all(store, []) == {"broken": "ValueError"} and store.groups("")[0]["n"] == 1


# ---------------------------------------------------------------- screens

@pytest.mark.parametrize("span", ["today", "week", "month", "all"])
def test_every_screen_shows_the_same_total(store, span):
    demo.fill(store)
    views = Views(store)
    home, total = views.home(span, 100), sum(t["usd"] for t in views.tasks(span))
    assert sum(s["usd"] for s in views.sessions(span)) == pytest.approx(total)
    assert sum(a["usd"] for a in home["agents"]) == pytest.approx(total)
    assert sum(m["usd"] for m in views.models(span)) == pytest.approx(total)
    assert home["cost"] == f"${total:,.2f}"
    for t in views.tasks(span)[:5]:
        detail = views.task(t["key"])
        assert sum(s["usd"] for s in detail["sessionList"]) == pytest.approx(detail["usd"])


def test_empty_log(store):
    home = Views(store).home("month", 0)
    assert home["empty"] and home["cost"] == "$0" and Views(store).tasks("all") == []


def test_unknown_costs_are_not_shown_as_zero(store):
    add(store, "1", "a", model="mystery", ts=time.time())
    store.add(Response("2", "antigravity", "g", time.time(), "", "C:/nowhere/app"))
    assert {t["cost"] for t in Views(store).tasks("all")} == {"No price", "Not recorded"}


def test_export(store, tmp_path):
    add(store, "1", "a")
    store.title("claude", "a", "=cmd()")
    assert store.export(tmp_path / "x.csv", store.names()) == 1
    assert "'=cmd()" in (tmp_path / "x.csv").read_text(encoding="utf-8-sig")


# ---------------------------------------------------------------- updates

def release(version, **changes):
    name = f"Saygac-Setup-{version}.exe"
    asset = {"name": name, "digest": "sha256:" + "a" * 64, "browser_download_url": f"{updates.PAGE}/download/v{version}/{name}"}
    return {"tag_name": f"v{version}", "published_at": "2026-12-24T10:00:00Z", "assets": [asset | changes.pop("asset", {})]} | changes


def test_only_verifiable_releases_newest_first():
    listed = [release("0.9.0"), release("0.10.0"), release("1.0.0", draft=True), release("1.1.0", prerelease=True), release("1.2.0", asset={"digest": None}),
              release("1.3.0", asset={"browser_download_url": "https://example.com/x.exe"}), release("1.4.0", tag_name="nightly")]
    assert [r.version for r in updates.parse(listed)] == ["0.10.0", "0.9.0"]


@pytest.mark.parametrize("same", [True, False])
def test_download_is_verified(monkeypatch, tmp_path, same):
    monkeypatch.setenv("SAYGAC_HOME", str(tmp_path))

    class Answer(io.BytesIO):
        headers = {"content-length": "9"}

    monkeypatch.setattr(updates.urllib.request, "urlopen", lambda *a, **k: Answer(b"installer"))
    wanted = updates.Release("0.2.0", "", "https://example.com/x", hashlib.sha256(b"installer" if same else b"other").hexdigest())
    if same:
        assert updates.download(wanted, lambda *a: None).read_bytes() == b"installer"
    else:
        with pytest.raises(updates.UpdateError):
            updates.download(wanted, lambda *a: None)
        assert not list((tmp_path / "updates").iterdir())


# ---------------------------------------------------------------- more agents

def numbers(store):
    return [tuple(r) for r in store.db.execute("SELECT inp, read, w5, out FROM responses ORDER BY ts, uid")]


def silent(store):
    return "SECRET" not in "\n".join(store.db.iterdump())


def test_prices_that_change_on_a_date():
    early, late = 1797000000, 1799000000  # December 2026 and January 2027
    assert Prices().cost("gemini-3.8-flash", 1_000_000, 0, 0, 0, 0, ts=early) == pytest.approx(0.75)
    assert Prices().cost("gemini-3.8-flash", 1_000_000, 0, 0, 0, 0, ts=late) == pytest.approx(1.5)
    assert Prices({"gemini-3.8-flash": [9, 0, 0, 0, 0]}).cost("gemini-3.8-flash", 1_000_000, 0, 0, 0, 0, ts=late) == 9


def copilot_use(**more):
    return {"inputTokens": 100, "cacheReadTokens": 60, "cacheWriteTokens": 30, "outputTokens": 7} | more


def test_copilot(store, tmp_path, monkeypatch):
    monkeypatch.setenv("COPILOT_HOME", str(tmp_path))
    root, at = tmp_path / "session-state", "2026-12-01T10:00:00Z"

    def record(n, owner="new"):
        return {"type": "session.usage_record", "id": f"r{n}", "timestamp": at, "data": {"usage": copilot_use(
            model="gpt-6-luna", accounting={"sourceSessionId": owner, "sequence": n}, copilotUsage={"totalNanoAiu": 5e10})}}

    def end(n, out, credits):
        return {"type": "session.shutdown", "id": f"e{n}", "timestamp": at, "data": {"modelMetrics": {"gpt-6-luna": {"usage": copilot_use(outputTokens=out), "totalNanoAiu": credits}}}}

    start = {"type": "session.start", "data": {"context": {"cwd": "C:/nowhere/app", "branch": "feature/z"}}}
    lines(root / "new" / "events.jsonl", [start, {"type": "user.message", "data": {"content": "SECRET"}}, record(1), record(2), end(1, 14, 1e11)])
    lines(root / "fork" / "events.jsonl", [start, record(1), record(2)])  # copied from the first session
    lines(root / "old" / "events.jsonl", [start, end(1, 7, 1e11), end(2, 7, 1e11), end(3, 9, 3e11)])  # totals that go on growing
    (root / "old" / "workspace.yaml").write_text("id: old\nname: Fix it\n", encoding="utf-8")
    readers.Copilot().read(store)
    by = {r["session"]: (r["n"], r["out"], r["cost"]) for r in store.groups("session")}
    assert sum(v[0] for v in by.values()) == 4  # two records, and two totals that had grown
    assert by["old"][1:] == (9, pytest.approx(3))
    assert sum(v[2] for v in by.values()) == pytest.approx(1 + 3)
    assert set(tasks(store)) == {"branch|C:/nowhere/app|feature/z"} and store.names()["session|copilot|old"] == "Fix it" and silent(store)


def test_gemini(store, tmp_path, monkeypatch):
    monkeypatch.setenv("GEMINI_CLI_HOME", str(tmp_path))
    place = tmp_path / ".gemini" / "tmp" / "app"
    answer = {"id": "m1", "type": "gemini", "timestamp": "2026-12-01T10:00:00Z", "model": "gemini-4-carbon", "content": "SECRET",
              "tokens": {"input": 100, "cached": 40, "output": 5, "thoughts": 3, "tool": 0, "total": 108}}
    lines(place / "chats" / "session-1.jsonl", [{"sessionId": "g1", "startTime": "2026-12-01T10:00:00Z"}, {"id": "u", "type": "user", "content": "SECRET"}, answer, answer,
                                                {"$set": {"summary": "Login"}}])
    (place / ".project_root").write_text("C:/nowhere/app", encoding="utf-8")
    (place / "chats" / "session-0.json").write_text(json.dumps({"sessionId": "g0", "messages": [answer]}), encoding="utf-8")
    readers.Gemini().read(store)
    assert numbers(store) == [(60, 40, 0, 8)] * 2 and store.names()["session|gemini|g1"] == "Login" and silent(store)
    assert store.groups("")[0]["projects"] == "C:/nowhere/app"


@pytest.mark.parametrize("thought_inside", [True, False])
def test_qwen(store, tmp_path, monkeypatch, thought_inside):
    monkeypatch.setattr(readers, "HOME", tmp_path)
    use = {"promptTokenCount": 100, "cachedContentTokenCount": 40, "candidatesTokenCount": 10, "thoughtsTokenCount": 4, "totalTokenCount": 110 if thought_inside else 114}
    row = {"type": "assistant", "uuid": "a", "sessionId": "q", "timestamp": "2026-12-01T10:00:00Z", "cwd": "C:/nowhere/app", "gitBranch": "feature/q", "model": "qwen3", "usageMetadata": use}
    lines(tmp_path / ".qwen" / "projects" / "p" / "chats" / "q.jsonl", [row, row])
    readers.Qwen().read(store)
    assert numbers(store) == [(60, 40, 0, 10 if thought_inside else 14)] and list(tasks(store)) == ["branch|C:/nowhere/app|feature/q"]


@pytest.mark.parametrize("agent", [readers.Cline(), readers.Roo(), readers.Kilo()])
def test_cline_and_its_copies(store, tmp_path, monkeypatch, agent):
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("XDG_DATA_HOME", str(tmp_path))
    monkeypatch.setattr(readers, "HOME", tmp_path)
    place = tmp_path / "Code" / "User" / "globalStorage" / agent.extension / "tasks" / "t1"
    place.mkdir(parents=True)

    def ask(ts, **use):
        return {"ts": ts, "type": "say", "say": "api_req_started", "text": json.dumps({"request": "SECRET"} | use)}

    rows = [ask(1796119200000, tokensIn=10, tokensOut=5, cacheReads=100, cacheWrites=20, cost=0.5), ask(1796119300000, tokensIn=130, tokensOut=5, cacheReads=100, apiProtocol="openai"), ask(1796119400000)]
    (place / "ui_messages.json").write_text(json.dumps(rows), encoding="utf-8")
    text = "SECRET <model>claude-opus-5-6</model>\n# Current Workspace Directory (C:\\nowhere\\app) Files"
    (place / "api_conversation_history.json").write_text(json.dumps([{"role": "user", "content": [{"type": "text", "text": text}]}]), encoding="utf-8")
    agent.read(store)
    row = store.groups("")[0]
    assert numbers(store) == [(10, 100, 20, 5), (30, 100, 0, 5)] and silent(store)
    assert (row["agents"], row["projects"], row["models"]) == (agent.key, "C:/nowhere/app", "claude-opus-5-6")
    assert row["cost"] == pytest.approx(0.5 + (30 * 4 + 100 * 0.2 + 5 * 20) / 1e6)


def test_pi_forks_count_once(store, tmp_path, monkeypatch):
    monkeypatch.setenv("PI_CODING_AGENT_DIR", str(tmp_path))
    said = {"type": "message", "id": "e1", "timestamp": "2026-12-01T10:00:00Z",
            "message": {"role": "assistant", "model": "claude-opus-5-6", "usage": {"input": 1, "output": 2, "cacheRead": 3, "cacheWrite": 4, "cost": {"total": 0.2}}}}
    for name in ("one", "two"):
        lines(tmp_path / "sessions" / "p" / f"{name}.jsonl", [{"type": "session", "id": name, "cwd": "C:/nowhere/app"}, said])
    readers.Pi().read(store)
    assert numbers(store) == [(1, 3, 4, 2)] and store.groups("")[0]["cost"] == 0.2


def test_goose(store, tmp_path, monkeypatch):
    monkeypatch.setenv("GOOSE_PATH_ROOT", str(tmp_path))
    (tmp_path / "data" / "sessions").mkdir(parents=True)
    db = sqlite3.connect(tmp_path / "data" / "sessions" / "sessions.db")
    db.execute("CREATE TABLE sessions (id, name, working_dir)")
    db.execute("CREATE TABLE usage_ledger (id, session_id, created_timestamp, model, input_tokens, output_tokens, cache_read_tokens, cache_write_tokens, cost)")
    db.execute("INSERT INTO sessions VALUES ('g', 'Docs', 'C:/nowhere/docs')")
    db.execute("INSERT INTO usage_ledger VALUES (1, 'g', 1796119200, 'claude-opus-5-6', 100, 5, 60, 10, NULL)")
    db.commit()
    db.close()
    readers.Goose().read(store)
    assert numbers(store) == [(30, 60, 10, 5)] and store.groups("")[0]["first"] == 1796119200 and store.names()["session|goose|g"] == "Docs"


def test_every_agent_has_its_own_colour():
    from saygac.views import COLOURS
    assert set(COLOURS) == set(readers.NAMES) and len(set(COLOURS.values())) == len(COLOURS)


def test_tray_agrees_with_home(store):
    demo.fill(store)
    views = Views(store)
    small, big = views.tray(50), views.home("today", 50)
    assert (small["cost"], small["tokens"], small["spent"], small["running"]) == (big["cost"], big["tokens"], big["spent"], big["running"])
    assert sum(a["usd"] for a in small["agents"]) == pytest.approx(sum(a["usd"] for a in big["agents"]))
