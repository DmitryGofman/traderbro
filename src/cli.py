"""traderbro CLI — the pre-trade discipline gate.

Usage:
  python -m src.cli gate --setup data/setups/example_setup.json
  python -m src.cli gate --setup -            # read setup JSON from stdin
  python -m src.cli gate --interactive        # answer prompts one by one
  python -m src.cli log --setup <file> [--result-usd N --result-r N ...]
  python -m src.cli review [--date YYYY-MM-DD]
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from . import config, journal, review
from .risk import govern
from .scorer import score_setup

# Setup flags the gate understands. (flag, prompt, default)
BOOL_FLAGS = [
    ("htf_smt", "Higher-timeframe SMT present?"),
    ("premium_discount_extreme", "At a premium/discount extreme?"),
    ("liquidity_target_clear", "Is the liquidity target clear?"),
    ("news_checked", "News checked?"),
    ("time_valid", "Valid time of day?"),
    ("entry_5m_fvg_ifvg", "5M FVG/IFVG entry?"),
    ("clean_displacement", "Clean displacement into the zone?"),
    ("entry_not_late", "Entry is NOT late?"),
    ("stop_logical", "Stop logically placed?"),
    ("target_liquidity_based", "Target based on liquidity (not random R)?"),
    ("smt_logic_clear", "NQ/ES/YM strength-weakness logic clear?"),
    ("direction_matches_smt", "Direction matches SMT?"),
    ("no_opposite_smt_fill", "No opposite-instrument SMT fill warning?"),
    ("not_already_played_out", "Trade has NOT already played out?"),
    ("calm", "Calm?"),
    ("not_rushing", "Not rushing?"),
    ("at_desk", "At desk (not on phone)?"),
    ("risk_matches_account", "Risk matches current account condition?"),
    ("entry_2m_only", "Is this a 2M-ONLY entry?"),
    ("before_ny_open", "Before NY open?"),
    ("exceptional_context", "Exceptional context (overrides pre-open)?"),
    ("entering_because_missed", "Entering because you MISSED the first move?"),
]

GREEN, RED, YELLOW, DIM, BOLD, RESET = (
    "\033[92m", "\033[91m", "\033[93m", "\033[2m", "\033[1m", "\033[0m"
)


def _ask_bool(prompt: str) -> bool:
    while True:
        ans = input(f"  {prompt} [y/n] ").strip().lower()
        if ans in ("y", "yes"):
            return True
        if ans in ("n", "no"):
            return False


def _interactive_setup() -> dict:
    setup: dict = {}
    print(f"{BOLD}Pre-trade checklist{RESET}")
    for flag, prompt in BOOL_FLAGS:
        setup[flag] = _ask_bool(prompt)
    setup["instrument"] = input("  Instrument [NQ]: ").strip() or "NQ"
    setup["direction"] = input("  Direction [long/short]: ").strip() or "long"
    setup["stop_points"] = float(input("  Stop size in points: ").strip() or 0)
    setup["buffer_usd"] = float(input("  Account buffer to drawdown ($): ").strip() or 0)
    setup["mental_state"] = input("  Mental state [calm]: ").strip() or "calm"
    setup.setdefault("session", "NY open")
    return setup


def _load_setup(arg: str) -> dict:
    if arg == "-":
        return json.load(sys.stdin)
    with open(arg) as fh:
        return json.load(fh)


def _run_gate(setup: dict) -> tuple:
    rules = config.load_rules()
    instruments = config.load_instruments()
    risk_cfg = config.load_risk_tiers()

    result = score_setup(setup, rules)
    risk = govern(
        instrument=setup.get("instrument", "NQ"),
        stop_points=float(setup.get("stop_points", 0) or 0),
        buffer_usd=float(setup.get("buffer_usd", 0) or 0),
        grade=result.grade,
        mental_state=setup.get("mental_state", "calm"),
        instruments=instruments,
        risk_cfg=risk_cfg,
    )
    return result, risk


def _print_gate(setup: dict, result, risk) -> None:
    print()
    print(f"{BOLD}── Setup score ──{RESET}")
    for section, pts in result.section_scores.items():
        print(f"  {section:<16} {pts:>3}")
    print(f"  {'TOTAL':<16} {result.score:>3} / 100   grade {BOLD}{result.grade}{RESET}")

    if result.hard_failed:
        print(f"\n{RED}{BOLD}✗ HARD FAIL{RESET}")
        for r in result.hard_fail_reasons:
            print(f"  {RED}• {r}{RESET}")

    if result.missing:
        print(f"\n{DIM}Missing confluences:{RESET}")
        print(f"  {DIM}{', '.join(result.missing)}{RESET}")

    print(f"\n{BOLD}── Risk governor ──{RESET}")
    print(f"  tier: {risk.tier}   cap: ${risk.max_risk_usd:.0f}   "
          f"per-contract risk: ${risk.risk_per_contract_usd:.0f}")
    if risk.allowed:
        print(f"  {GREEN}size: {risk.contracts} contract(s) → "
              f"${risk.dollar_risk_usd:.0f} risk{RESET}")
    print(f"  {DIM}{risk.reason}{RESET}")

    # Final verdict.
    print(f"\n{BOLD}── Verdict ──{RESET}")
    if result.hard_failed or not risk.allowed:
        action = "SKIP" if result.hard_failed else "NO LIVE TRADE"
        if not result.hard_failed and result.grade == "low":
            action = "PAPER ONLY"
        print(f"  {RED}{BOLD}{action}{RESET}")
    elif result.grade == "A":
        print(f"  {GREEN}{BOLD}ENTER — {risk.contracts} contract(s), "
              f"${risk.dollar_risk_usd:.0f} risk{RESET}")
    else:  # B grade, allowed
        print(f"  {YELLOW}{BOLD}ENTER (B-grade, reduced size) — "
              f"{risk.contracts} contract(s), ${risk.dollar_risk_usd:.0f} risk{RESET}")
    print()


def cmd_gate(args) -> int:
    setup = _interactive_setup() if args.interactive else _load_setup(args.setup)
    result, risk = _run_gate(setup)
    _print_gate(setup, result, risk)

    if args.log:
        rec = journal.new_record(
            instrument=setup.get("instrument"),
            direction=setup.get("direction"),
            session=setup.get("session"),
            news_checked=setup.get("news_checked"),
            mental_state=setup.get("mental_state"),
            grade=result.grade,
            score=result.score,
            planned_risk_usd=round(risk.dollar_risk_usd, 2),
        )
        total = journal.append(rec)
        print(f"{DIM}Logged as trade #{total} (fill in result later with `log`).{RESET}")
    return 0 if (not result.hard_failed and risk.allowed) else 1


def cmd_log(args) -> int:
    setup = _load_setup(args.setup) if args.setup else {}
    rec = journal.new_record(
        instrument=setup.get("instrument") or args.instrument,
        direction=setup.get("direction") or args.direction,
        session=setup.get("session"),
        setup_type=args.setup_type,
        entry_model=args.entry_model,
        news_checked=setup.get("news_checked"),
        mental_state=setup.get("mental_state") or args.mental_state,
        result_usd=args.result_usd,
        result_r=args.result_r,
        risk_usd=args.risk_usd,
        mistakes=args.mistake or [],
        lesson=args.lesson,
    )
    total = journal.append(rec)
    print(f"Logged trade #{total} to {config.TRADES_FILE}")
    return 0


def cmd_review(args) -> int:
    end = date.fromisoformat(args.date) if args.date else date.today()
    path, metrics = review.generate(end)
    print(f"Wrote {path}")
    print(f"  trades={metrics['n_trades']}  win_rate={metrics['win_rate']}%  "
          f"P/L=${metrics['total_pl']}  totalR={metrics['total_r']}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="traderbro", description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("gate", help="Score a setup + governed risk + verdict")
    g.add_argument("--setup", help="Path to setup JSON, or '-' for stdin")
    g.add_argument("--interactive", action="store_true", help="Answer prompts live")
    g.add_argument("--log", action="store_true", help="Log this setup to the journal")
    g.set_defaults(func=cmd_gate)

    l = sub.add_parser("log", help="Log a trade record (with result)")
    l.add_argument("--setup", help="Optional setup JSON to pull fields from")
    l.add_argument("--instrument")
    l.add_argument("--direction")
    l.add_argument("--setup-type", dest="setup_type")
    l.add_argument("--entry-model", dest="entry_model")
    l.add_argument("--mental-state", dest="mental_state")
    l.add_argument("--result-usd", dest="result_usd", type=float, default=0)
    l.add_argument("--result-r", dest="result_r", type=float, default=0)
    l.add_argument("--risk-usd", dest="risk_usd", type=float, default=0)
    l.add_argument("--mistake", action="append", help="Repeatable")
    l.add_argument("--lesson", default="")
    l.set_defaults(func=cmd_log)

    r = sub.add_parser("review", help="Generate a weekly review")
    r.add_argument("--date", help="Week-ending date YYYY-MM-DD (default today)")
    r.set_defaults(func=cmd_review)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "gate" and not args.interactive and not args.setup:
        print("gate needs --setup <file|-> or --interactive", file=sys.stderr)
        return 2
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
