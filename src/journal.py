"""Trade journal. Appends structured trade records to data/trades.json."""
from __future__ import annotations

from datetime import datetime, timezone

from . import config

# Canonical record shape. Mirrors the spec's Required Fields.
FIELDS = [
    "date", "instrument", "direction", "session", "setup_type",
    "timeframes_used", "entry_model", "higher_timeframe_bias",
    "premium_discount", "news_checked", "mental_state",
    "risk_usd", "planned_risk_usd", "result_usd", "result_r",
    "grade", "score", "pros", "cons", "mistakes", "lesson", "rule_update",
]


def new_record(**kwargs) -> dict:
    rec = {
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "instrument": None, "direction": None, "session": None,
        "setup_type": None, "timeframes_used": [], "entry_model": None,
        "higher_timeframe_bias": "unclear", "premium_discount": "unknown",
        "news_checked": False, "mental_state": "balanced",
        "risk_usd": 0, "planned_risk_usd": 0, "result_usd": 0, "result_r": 0,
        "grade": None, "score": None,
        "pros": [], "cons": [], "mistakes": [], "lesson": "", "rule_update": "",
        "logged_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    rec.update({k: v for k, v in kwargs.items() if v is not None})
    return rec


def append(record: dict) -> int:
    """Append a record; return the new total number of trades."""
    trades = config.load_trades()
    trades.append(record)
    config.save_trades(trades)
    return len(trades)
