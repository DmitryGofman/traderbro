"""Weekly review. Aggregates trades.json into the metrics from the spec and
writes a blunt, behavior-focused Markdown summary into reviews/weekly/.
"""
from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta

from . import config


def _trade_date(t: dict) -> date | None:
    try:
        return datetime.strptime(t["date"], "%Y-%m-%d").date()
    except (KeyError, ValueError, TypeError):
        return None


def filter_week(trades: list[dict], end: date) -> list[dict]:
    """Trades within the 7-day window ending on `end` (inclusive)."""
    start = end - timedelta(days=6)
    out = []
    for t in trades:
        d = _trade_date(t)
        if d and start <= d <= end:
            out.append(t)
    return out


def compute_metrics(trades: list[dict]) -> dict:
    n = len(trades)
    wins = [t for t in trades if (t.get("result_usd") or 0) > 0]
    rs = [t.get("result_r") or 0 for t in trades]
    pl = sum(t.get("result_usd") or 0 for t in trades)

    setup_pl: Counter = Counter()
    for t in trades:
        st = t.get("setup_type") or "unknown"
        setup_pl[st] += t.get("result_usd") or 0

    mistakes: Counter = Counter()
    for t in trades:
        for m in t.get("mistakes") or []:
            mistakes[m] += 1

    def count_if(pred) -> int:
        return sum(1 for t in trades if pred(t))

    return {
        "n_trades": n,
        "win_rate": round(100 * len(wins) / n, 1) if n else 0.0,
        "avg_r": round(sum(rs) / n, 2) if n else 0.0,
        "total_r": round(sum(rs), 2),
        "total_pl": round(pl, 2),
        "best_setup": max(setup_pl.items(), key=lambda kv: kv[1])[0] if setup_pl else None,
        "worst_setup": min(setup_pl.items(), key=lambda kv: kv[1])[0] if setup_pl else None,
        "n_a_setups": count_if(lambda t: t.get("grade") == "A"),
        "n_2m_entries": count_if(lambda t: "2M" in (t.get("entry_model") or "")),
        "n_no_news": count_if(lambda t: not t.get("news_checked")),
        "n_forced": count_if(
            lambda t: any("forc" in m.lower() or "miss" in m.lower()
                          for m in (t.get("mistakes") or []))
        ),
        "n_early_stop": count_if(
            lambda t: any("stop" in m.lower() for m in (t.get("mistakes") or []))
        ),
        "mistakes": mistakes.most_common(),
        "setup_pl": dict(setup_pl),
    }


def render_markdown(metrics: dict, end: date, trades: list[dict]) -> str:
    m = metrics
    lines = [
        f"# Weekly Review — week ending {end.isoformat()}",
        "",
        "## Stats",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Trades | {m['n_trades']} |",
        f"| Win rate | {m['win_rate']}% |",
        f"| Total P/L | ${m['total_pl']} |",
        f"| Total R | {m['total_r']} |",
        f"| Avg R | {m['avg_r']} |",
        f"| A-setups taken | {m['n_a_setups']} |",
        f"| 2M entries | {m['n_2m_entries']} |",
        f"| Trades with no news check | {m['n_no_news']} |",
        f"| Forced / missed-move trades | {m['n_forced']} |",
        f"| Stop-management mistakes | {m['n_early_stop']} |",
        f"| Best setup type | {m['best_setup']} |",
        f"| Worst setup type | {m['worst_setup']} |",
        "",
        "## Repeated mistakes",
        "",
    ]
    if m["mistakes"]:
        for label, count in m["mistakes"]:
            lines.append(f"- {label} — {count}x")
    else:
        lines.append("- None recorded. (Are you actually logging mistakes?)")

    lines += ["", "## Setup P/L breakdown", ""]
    for st, pl in sorted(m["setup_pl"].items(), key=lambda kv: kv[1], reverse=True):
        lines.append(f"- {st}: ${round(pl, 2)}")

    # Blunt automated callouts tied to the trader's stated problems.
    lines += ["", "## Discipline flags", ""]
    callouts = []
    if m["n_no_news"]:
        callouts.append(f"{m['n_no_news']} trade(s) with no news check — this is a hard-fail rule.")
    if m["n_2m_entries"]:
        callouts.append(f"{m['n_2m_entries']} trade(s) entered on a 2M model — your lowest-probability bucket.")
    if m["n_forced"]:
        callouts.append(f"{m['n_forced']} forced / chased trade(s) after missing the original move.")
    if m["n_early_stop"]:
        callouts.append(f"{m['n_early_stop']} trade(s) hurt by stop management (moved too fast / trailed into a loss).")
    if m["n_trades"] and m["n_a_setups"] / m["n_trades"] < 0.5:
        callouts.append("Fewer than half your trades were A-setups. You are taking too many B/C trades.")
    if not callouts:
        callouts.append("No discipline flags this week. Keep the standard high.")
    for c in callouts:
        lines.append(f"- {c}")

    lines += ["", "## Next session focus", "",
              "_Fill in after reading the flags above. Pick ONE behavior to fix._", ""]
    return "\n".join(lines)


def generate(end: date | None = None) -> tuple[str, dict]:
    end = end or date.today()
    trades = filter_week(config.load_trades(), end)
    metrics = compute_metrics(trades)
    md = render_markdown(metrics, end, trades)
    out_dir = config.ROOT / "reviews" / "weekly"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{end.isoformat()}.md"
    out_path.write_text(md + "\n")
    return str(out_path), metrics
