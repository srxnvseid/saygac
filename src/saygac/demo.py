"""Made-up work for screenshots and for trying Saygac without any agent."""
from __future__ import annotations

import random
import time

from .store import Response, Store

WORK = [("Add dark mode to the shop", "C:/code/bookshop", "feature/dark-mode", ("claude", "codex")), ("Fix the login redirect", "C:/code/bookshop", "main", ("claude",)),
        ("Checkout with saved cards", "C:/code/bookshop", "feature/saved-cards", ("claude", "opencode")), ("Weekly report as PDF", "C:/code/reports", "main", ("codex",)),
        ("Speed up the search page", "C:/code/bookshop", "main", ("claude",)), ("Import old customers", "C:/code/reports", "feature/import", ("codex", "claude")),
        ("Write the API guide", "C:/code/docs", "main", ("opencode",)), ("Upgrade to the new framework", "C:/code/bookshop", "upgrade", ("claude", "codex")),
        ("Clean up unused styles", "C:/code/docs", "main", ("grok",)), ("Research map libraries", "C:/code/maps", "main", ("cursor",)),
        ("Offline map tiles", "C:/code/maps", "feature/offline", ("antigravity",)), ("Tests for the price rules", "C:/code/bookshop", "main", ("claude",))]
MODELS = {"claude": ["claude-opus-5-6", "claude-sonnet-5-6"], "codex": ["gpt-6.2-sol"], "copilot": ["gpt-6-luna"], "gemini": ["gemini-4-hydrogen"], "opencode": ["deepseek-v4.1-flash-free"], "antigravity": ["gemini-4-neon", "gemini-4-carbon"],
          "grok": ["grok-4.7"], "cursor": [""]}

PLANS = {"claude": [["", 100, ""]], "codex": [["", 20, ""]], "grok": [["", 30, ""]]}


def fill(store: Store) -> None:
    dice, now, count = random.Random(7), time.time(), 0
    for turn in range(46):
        name, folder, branch, agents = WORK[turn % len(WORK)]
        agent = dice.choice(agents)
        session, ts = f"demo-{turn}", now - 60 - (turn * 0.62 + dice.random() * 0.3) * 86400
        store.title(agent, session, name)
        for _ in range(1 if agent == "cursor" else dice.randint(25, 130)):
            ts += dice.uniform(8, 110)
            if ts > now:
                break
            count += 1
            empty = agent == "cursor"
            store.add(Response(f"demo:{count}", agent, session, ts, dice.choice(MODELS[agent]), folder, branch, 0 if empty else dice.randint(2, 4000),
                               0 if empty else dice.randint(30_000, 170_000), 0, 0 if empty else dice.randint(500, 9000), 0 if empty else dice.randint(200, 3500),
                               given=0.0 if agent == "opencode" else None))
    for key, name in (("branch|C:/code/bookshop|feature/dark-mode", "Dark mode"), ("branch|C:/code/bookshop|feature/saved-cards", "Checkout with saved cards"),
                      ("branch|C:/code/reports|feature/import", "Import old customers"), ("branch|C:/code/bookshop|upgrade", "Framework upgrade"),
                      ("branch|C:/code/maps|feature/offline", "Offline maps")):
        store.rename(key, name)
    store.start("Fix the login redirect", "C:/code/bookshop", now - 1500)
    for i in range(14):
        store.add(Response(f"demo:live{i}", "claude", "demo-live", now - 1400 + i * 99, "claude-opus-5-6", "C:/code/bookshop", "main", 900, 90_000, 0, 5000, 1400))
    store.title("claude", "demo-live", "Fix the login redirect")
    store.commit()
