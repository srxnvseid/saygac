"""Turns the log into what the screens show. No Qt in here."""
from __future__ import annotations

import time
from datetime import datetime, timedelta
from typing import Any

from .readers import NAMES
from .store import Store

COLOURS = {"claude": "#e08a68", "codex": "#4cc2a0", "copilot": "#e87bb8", "opencode": "#9d97ff", "gemini": "#4f8ff7", "cline": "#e5c558", "roo": "#c98f5a",
           "kilo": "#d8e06a", "qwen": "#b57bf0", "goose": "#a9b3bd", "pi": "#f2777a", "antigravity": "#7cc7f2",
           "grok": "#f0f0f0", "deepseek": "#5a62e8", "kimi": "#63d471", "cursor": "#8a7f72"}
LIVE = 120  # seconds after its last response a session still counts as working
RANGES = {"today": 0, "week": 6, "month": 29}


def money(value: float | None) -> str:
    if value is None:
        return ""
    return "$0" if value == 0 else "under $0.01" if value < 0.01 else f"${value:,.2f}"


def tokens(value: int) -> str:
    for size, letter in ((1e9, "B"), (1e6, "M"), (1e3, "K")):
        if value >= size:
            return f"{value / size:.1f}{letter}".replace(".0", "")
    return str(value)


def lasting(seconds: float) -> str:
    minutes = round(seconds / 60)
    if minutes < 1:
        return "under 1 min"
    return f"{minutes} min" if minutes < 60 else f"{minutes // 60} h {minutes % 60} min"


def day(ts: float) -> str:
    moment, today = datetime.fromtimestamp(ts), datetime.now().date()
    name = {0: "Today", 1: "Yesterday"}.get((today - moment.date()).days)
    return f"{name or f'{moment.day} {moment:%b}' + ('' if moment.year == today.year else f' {moment.year}')} {moment:%H:%M}"


def since(span: str) -> float:
    if span not in RANGES:
        return 0
    return (datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) - timedelta(days=RANGES[span])).timestamp()


def short(project: str) -> str:
    return project.rstrip("/").rsplit("/", 1)[-1] if project else "No folder"


def cost_text(row) -> str:
    """Never shows a cost that is not known as if it were zero."""
    if row["tokens"] == 0 and row["unrecorded"]:
        return "Not recorded"
    if row["cost"] is None:
        return "No price"
    return money(row["cost"]) + ("+" if row["unpriced"] else "")


def new_plan(history: list, price: float, month: str) -> list:
    """Prices of a plan as [from month, price, month it was typed in]. The first one counts for all months before too, and a later one from its month on."""
    if history and history[-1][2] == month:
        history = [*history[:-1], [history[-1][0], price, month]]  # typed in again, so the first try was a mistake
    elif price != (history[-1][1] if history else 0):
        history = [*history, [month if history else "", price, month]]
    return history if any(h[1] for h in history) else []


class Views:
    def __init__(self, store: Store):
        self.store = store
        self.plans: dict[str, list] = {}  # by agent, see new_plan
        self.extras: dict[str, dict[str, float]] = {}  # by month and agent

    # ------------------------------------------------------------ what the person really pays

    def pays(self, agent: str, month: str) -> float:
        plan = next((price for start, price, _ in reversed(self.plans.get(agent, [])) if start <= month), 0)
        return plan + self.extras.get(month, {}).get(agent, 0)

    def shares(self, start: float = 0) -> dict[str, float]:
        """What was paid, shared out among the tasks. Each month and agent on its own, by cost at API prices."""
        paying = sorted(set(self.plans) | {a for m in self.extras.values() for a in m})
        if not paying:
            return {}
        rows = self.store.ask(f"""SELECT strftime('%Y-%m', ts, 'unixepoch', 'localtime') AS month, agent, task, sum(cost) AS cost, sum(CASE WHEN ts >= ? THEN cost END) AS part
            FROM responses WHERE cost > 0 AND agent IN ({','.join('?' * len(paying))}) GROUP BY month, agent, task""", (start, *paying))
        whole: dict[tuple, float] = {}
        for r in rows:
            whole[r["month"], r["agent"]] = whole.get((r["month"], r["agent"]), 0) + r["cost"]
        found: dict[str, float] = {}
        for r in rows:
            if r["part"] and (paid := self.pays(r["agent"], r["month"])):
                found[r["task"]] = found.get(r["task"], 0) + paid * r["part"] / whole[r["month"], r["agent"]]
        return found

    def paid(self) -> dict[str, Any]:
        """This month: what is paid, and what the same use is worth at API prices. Only agents with a price count."""
        now = datetime.now()
        month, start = f"{now:%Y-%m}", now.replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()
        paying = {a: p for a in NAMES if (p := self.pays(a, month))}
        used = [r for r in self.store.groups("agent", start) if r["agent"] in paying] if paying else []
        total, worth = sum(paying.values()), sum(r["cost"] or 0 for r in used)
        return {"paid": money(total) if paying else "", "paidUsd": total, "worth": money(worth) + ("+" if any(r["unpriced"] for r in used) else ""), "worthUsd": worth,
                "times": "" if not paying else f"{worth / total:.1f} times what you pay" if worth >= total else f"{worth / total:.0%} of what you pay", "paidFor": ", ".join(NAMES[a] for a in paying)}

    def label(self, key: str, names: dict[str, str], ts: float = 0) -> str:
        if names.get(key):
            return names[key]
        kind, rest = key.split("|", 1)
        if kind == "branch":
            return rest.split("|", 1)[1]
        return f"Untitled session, {day(ts)}" if ts else "Untitled session"

    def row(self, r) -> dict[str, Any]:
        agents = sorted((r["agents"] or "").split(","))
        return {"cost": cost_text(r), "usd": r["cost"] or 0, "tokens": tokens(r["tokens"]) if r["tokens"] else "", "count": r["n"], "sessions": r["sessions"],
                "active": lasting(r["active"]) if r["tokens"] else "", "when": day(r["last"]), "last": r["last"],
                "agents": ", ".join(NAMES.get(a, a) for a in agents), "colours": [COLOURS.get(a, "#999999") for a in agents],
                "projects": ", ".join(sorted({short(p) for p in (r["projects"] or "").split(",")})),
                "split": [{"name": n, "text": tokens(v), "share": v / r["tokens"] if r["tokens"] else 0} for n, v in
                          (("New input", r["inp"]), ("Read from cache", r["read"]), ("Written to cache", r["written"]), ("Output", r["out"]))]}

    def tasks(self, span: str, text: str = "", sort: str = "recent") -> list[dict[str, Any]]:
        names, shares, found = self.store.names(), self.shares(since(span)), []
        for r in self.store.groups("task", since(span)):
            item = self.row(r) | {"key": r["task"], "name": self.label(r["task"], names, r["first"]), "share": money(shares.get(r["task"]))}
            if text.lower() in f"{item['name']} {item['projects']} {item['agents']}".lower():
                found.append(item)
        return sorted(found, key=lambda i: -i["usd"]) if sort == "cost" else found

    def sessions(self, span: str, text: str = "", where: str = "1", args: tuple = ()) -> list[dict[str, Any]]:
        names, found = self.store.names(), []
        for r in self.store.groups("agent, session, task", since(span), where, args):
            own = f"session|{r['agent']}|{r['session']}"
            item = self.row(r) | {"agent": r["agent"], "id": r["session"], "name": self.label(own, names, r["first"]),
                                  "task": self.label(r["task"], names, r["first"]), "key": r["task"], "models": (r["models"] or "").replace(",", ", "),
                                  "moved": (r["agent"], r["session"]) in self.store.moved, "live": time.time() - r["last"] < LIVE and r["tokens"] > 0}
            if text.lower() in f"{item['name']} {item['projects']} {item['agents']} {item['models']} {item['task']}".lower():
                found.append(item)
        return found

    def models(self, span: str = "all", where: str = "1", args: tuple = ()) -> list[dict[str, Any]]:
        rows = self.store.groups("model", since(span), f"model != '' AND {where}", args)
        return [self.row(r) | {"name": r["model"], "rates": self.store.prices.rates(r["model"]) or [], "own": r["model"] in self.store.prices.own}
                for r in sorted(rows, key=lambda r: -(r["cost"] or 0))]

    def task(self, key: str) -> dict[str, Any]:
        rows = self.store.groups("task", 0, "task = ?", (key,))
        if not rows:
            return {}
        names, kind = self.store.names(), key.split("|", 1)[0]
        put_in = self.store.db.execute("SELECT count(*) FROM tasks WHERE into_task = ?", (key,)).fetchone()[0] + sum(t == key for t in self.store.moved.values())
        return self.row(rows[0]) | {"key": key, "name": self.label(key, names, rows[0]["first"]), "kind": kind, "began": day(rows[0]["first"]), "changed": put_in > 0, "share": money(self.shares().get(key)),
                                    "sessionList": self.sessions("all", "", "task = ?", (key,)), "modelList": self.models("all", "task = ?", (key,))}

    def bars(self, span: str) -> list[dict[str, Any]]:
        """Cost over time, by agent: hours for today, days up to two months, else weeks."""
        start, now = since(span), datetime.now()
        if not start:
            first = self.store.ask("SELECT min(ts) FROM responses WHERE model != ''")[0][0] or time.time()
            start = datetime.fromtimestamp(first).replace(hour=0, minute=0, second=0, microsecond=0).timestamp()
        begin = datetime.fromtimestamp(start)
        days = (now.date() - begin.date()).days + 1
        step = timedelta(hours=1) if span == "today" else timedelta(days=1 if days <= 62 else 7)
        count = 24 if span == "today" else -(-days // step.days)
        sums: list[dict[str, float]] = [{} for _ in range(count)]
        for r in self.store.ask("SELECT strftime('%Y-%m-%d %H', ts, 'unixepoch', 'localtime') AS hour, agent, sum(cost) AS cost FROM responses WHERE ts >= ? AND cost > 0 GROUP BY hour, agent", (start,)):
            moment = datetime.strptime(r["hour"], "%Y-%m-%d %H")
            at = moment.hour if span == "today" else (moment.date() - begin.date()).days // step.days
            if 0 <= at < count:
                sums[at][r["agent"]] = sums[at].get(r["agent"], 0) + r["cost"]
        top, result = max((sum(s.values()) for s in sums), default=0) or 1, []
        for i, s in enumerate(sums):
            moment = begin + i * step
            name = f"{moment:%H}:00" if span == "today" else f"{moment.day} {moment:%b}"
            result.append({"name": name, "text": ("Week from " if step.days == 7 else "") + f"{name}: {money(sum(s.values()))}",
                           "parts": [{"share": s[a] / top, "colour": COLOURS[a]} for a in COLOURS if a in s]})
        return result

    def running(self) -> dict[str, Any] | None:
        now = self.store.running()
        if not now:
            return None
        used = self.store.groups("task", 0, "task = ?", (now["key"],))
        return {"key": now["key"], "name": now["name"], "project": short(now["project"]) if now["project"] else "Any folder",
                "since": day(now["start"]), "cost": cost_text(used[0]) if used else "$0", "tokens": tokens(used[0]["tokens"]) if used else "0", "used": bool(used)}

    def spent(self, budget: float) -> dict[str, Any]:
        month = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0).timestamp()
        value = self.store.ask("SELECT coalesce(sum(cost), 0) FROM responses WHERE ts >= ?", (month,))[0][0]
        return {"spent": money(value), "spentUsd": value, "budget": budget, "budgetText": money(budget)}

    def tray(self, budget: float) -> dict[str, Any]:
        start = since("today")
        total, agents = self.store.groups("", start)[0], [self.row(r) | {"name": NAMES[r["agent"]]} for r in self.store.groups("agent", start)]
        return {"cost": money(total["cost"] or 0), "tokens": tokens(total["tokens"] or 0), "agents": sorted(agents, key=lambda a: -a["usd"]),
                "running": self.running()} | self.spent(budget)

    def home(self, span: str, budget: float) -> dict[str, Any]:
        start, total = since(span), self.store.groups("", since(span))[0]
        agents = [self.row(r) | {"name": NAMES[r["agent"]]} for r in self.store.groups("agent", start)]
        empty = not total["n"]
        return {"empty": empty, "cost": "$0" if empty or total["cost"] is None else money(total["cost"]), "tokens": tokens(total["tokens"] or 0),
                "sessions": total["sessions"], "active": lasting(total["active"] or 0), "unpriced": total["unpriced"] or 0, "unrecorded": total["unrecorded"] or 0,
                "cached": f"{total['read'] / max(1, total['inp'] + total['read'] + total['written']):.0%}" if not empty else "",
                "bars": self.bars(span), "top": self.tasks(span, sort="cost")[:5], "agents": sorted(agents, key=lambda a: -a["usd"]),
                "live": [s for s in self.sessions("today") if s["live"]], "running": self.running()} | self.spent(budget) | self.paid()
