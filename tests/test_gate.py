"""Smoke + behavior tests for the discipline gate. Run: python -m pytest -q
(or plain `python tests/test_gate.py`)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import config
from src.scorer import score_setup
from src.risk import govern, pick_tier


def _load(name):
    with open(ROOT / "data" / "setups" / name) as fh:
        return json.load(fh)


def test_clean_setup_is_grade_a_and_tradeable():
    rules = config.load_rules()
    res = score_setup(_load("example_setup.json"), rules)
    assert res.score == 100
    assert res.grade == "A"
    assert not res.hard_failed
    assert res.tradeable_live


def test_bad_setup_hard_fails():
    rules = config.load_rules()
    res = score_setup(_load("bad_setup_2m_chase.json"), rules)
    assert res.hard_failed
    assert res.grade == "fail"
    # Multiple hard fails should fire (news, 2M-only, pre-open, chase, played out).
    assert len(res.hard_fail_reasons) >= 4


def test_pre_open_with_exceptional_context_escapes_hardfail():
    rules = config.load_rules()
    setup = _load("example_setup.json")
    setup["before_ny_open"] = True
    setup["exceptional_context"] = True
    res = score_setup(setup, rules)
    assert not any("before NY open" in r for r in res.hard_fail_reasons)


def test_risk_tier_selection():
    tiers = config.load_risk_tiers()["tiers"]
    assert pick_tier(2000, tiers) == "healthy"
    assert pick_tier(600, tiers) == "medium"
    assert pick_tier(100, tiers) == "tight"


def test_risk_governor_blocks_bad_mental_state():
    inst = config.load_instruments()
    rc = config.load_risk_tiers()
    r = govern(instrument="NQ", stop_points=20, buffer_usd=2000,
               grade="A", mental_state="tilted", instruments=inst, risk_cfg=rc)
    assert not r.allowed


def test_risk_governor_sizes_a_grade():
    inst = config.load_instruments()
    rc = config.load_risk_tiers()
    # NQ stop 30pts -> $600/contract, healthy A cap $100 -> 0 contracts (too big).
    r = govern(instrument="NQ", stop_points=30, buffer_usd=2000,
               grade="A", mental_state="calm", instruments=inst, risk_cfg=rc)
    assert not r.allowed  # NQ is too big for a $100 cap on a 30pt stop
    # MNQ same stop -> $60/contract -> 1 contract fits.
    r2 = govern(instrument="MNQ", stop_points=30, buffer_usd=2000,
                grade="A", mental_state="calm", instruments=inst, risk_cfg=rc)
    assert r2.allowed and r2.contracts >= 1


def test_b_grade_halves_risk():
    inst = config.load_instruments()
    rc = config.load_risk_tiers()
    a = govern(instrument="MNQ", stop_points=10, buffer_usd=2000,
               grade="A", mental_state="calm", instruments=inst, risk_cfg=rc)
    b = govern(instrument="MNQ", stop_points=10, buffer_usd=2000,
               grade="B", mental_state="calm", instruments=inst, risk_cfg=rc)
    assert b.max_risk_usd == a.max_risk_usd * 0.5


if __name__ == "__main__":
    import traceback
    funcs = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    failed = 0
    for fn in funcs:
        try:
            fn()
            print(f"PASS {fn.__name__}")
        except Exception:
            failed += 1
            print(f"FAIL {fn.__name__}")
            traceback.print_exc()
    print(f"\n{len(funcs) - failed}/{len(funcs)} passed")
    sys.exit(1 if failed else 0)
