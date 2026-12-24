"""Token prices, and what one response would cost at them."""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path

TABLE = json.loads((Path(__file__).parent / "prices.json").read_text(encoding="utf-8"))
COLUMNS = TABLE["columns"]


def plain(model: str) -> str:
    """The name in the price list: no provider in front, no date or context size at the end."""
    name = model.lower().rsplit("/", 1)[-1]
    name = re.sub(r"\[.*?\]$", "", name)
    return re.sub(r"-(\d{8}|\d{4}-\d{2}-\d{2})$", "", name)


def busy(name: str, ts: float | None) -> bool:
    """Whether a model cost more at that moment, because its maker charges more at busy hours on weekdays."""
    if name not in TABLE["peak"]["models"] or ts is None:
        return False
    moment = datetime.fromtimestamp(ts, timezone.utc)
    return moment.weekday() < 5 and any(start <= moment.hour < stop for start, stop in TABLE["peak"]["utc_hours"])


class Prices:
    def __init__(self, own: dict[str, list[float]] | None = None):
        self.own = own or {}  # what the person typed in, by plain model name

    def rates(self, model: str, ts: float | None = None) -> list[float] | None:
        """The price at that moment, or today's."""
        name = plain(model)
        later = TABLE["changes"].get(name)
        if later and name not in self.own and (datetime.fromtimestamp(ts) if ts else datetime.now()) >= datetime.fromisoformat(later["from"]):
            return later["rates"]
        return self.own.get(name) or TABLE["models"].get(name)

    def cost(self, model: str, inp: int, read: int, w5: int, w1: int, out: int, searches: int = 0, fast: bool = False,
             ts: float | None = None) -> float | None:
        """US dollars, or None when the price is not known. Never a guess."""
        rates = self.rates(model, ts)
        if rates is None:
            return None
        name, into, outof = plain(model), 1.0, 1.0
        if name not in self.own:
            for start, rule in TABLE["long_prompts"].items():
                if name.startswith(start) and name not in rule.get("except", []) and inp + read + w5 + w1 > rule["over"]:
                    into, outof = rule["input_times"], rule["output_times"]
            if fast:
                times = next((t for start, t in TABLE["fast_times"].items() if name.startswith(start)), 1)
                into, outof = into * times, outof * times
            if busy(name, ts):
                into, outof = into * TABLE["peak"]["times"], outof * TABLE["peak"]["times"]
        i, r, a, b, o = rates
        return ((inp * i + read * r + w5 * a + w1 * b) * into + out * o * outof) / 1e6 + searches * TABLE["web_search"]
