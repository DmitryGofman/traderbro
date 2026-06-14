# traderbro

A pre-trade **discipline gate** for a TradingView-based NQ/ES/YM trader.

This is the "process layer" — it does not give signals. It blocks bad trades,
forces cleaner setups, sizes risk against your account drawdown, and makes your
repeated mistakes impossible to ignore. The TradingView/Pine "signal layer"
(SMT + FVG/IFVG indicator) is a separate, later phase.

## What it does

1. **A-Setup scorer** — scores a setup 0–100 against a rubric and rejects it on
   any hard-fail condition (no news check, 2M-only entry, pre-open without
   context, chasing a missed move, target already hit).
2. **Risk governor** — picks a risk tier from your drawdown buffer, applies a
   grade multiplier (A = full, B = half, below B = paper only), and returns a
   concrete contract count or a hard "no live trade".
3. **Journal** — appends structured trade records to `data/trades.json`.
4. **Weekly review** — aggregates the week into blunt, behavior-focused stats
   and discipline flags in `reviews/weekly/`.

All trading rules live in `config/rules.yaml` — **edit your rules there, not in
code.**

## Setup

```bash
pip install -r requirements.txt
```

## Usage

Score a setup from a JSON file (see `data/setups/example_setup.json`):

```bash
python -m src.cli gate --setup data/setups/example_setup.json
```

Run the checklist interactively (answer y/n prompts at the desk):

```bash
python -m src.cli gate --interactive
```

Score and log the setup to your journal in one step:

```bash
python -m src.cli gate --setup data/setups/example_setup.json --log
```

Log a completed trade with its result and any mistakes:

```bash
python -m src.cli log --instrument MNQ --setup-type "SMT + IFVG" \
  --entry-model "5M IFVG" --result-usd 180 --result-r 3 --risk-usd 60 \
  --mistake "moved stop too early" --lesson "Held to liquidity target"
```

Generate the weekly review:

```bash
python -m src.cli review            # week ending today
python -m src.cli review --date 2026-06-14
```

Run the tests:

```bash
python tests/test_gate.py           # or: python -m pytest -q
```

## The setup JSON

A setup is a flat dict of yes/no confluences plus a few values. The flags map
1:1 to the scoring rubric in `config/rules.yaml`. The important ones:

| Field | Meaning |
| --- | --- |
| `instrument` | NQ / MNQ / ES / MES / YM / MYM |
| `stop_points` | stop size in points (drives dollar risk) |
| `buffer_usd` | distance to your drawdown threshold (picks the risk tier) |
| `mental_state` | `calm` is fine; `rushed`/`distracted`/`tilted` block live trades |
| `news_checked` | **hard fail if false** |
| `entry_2m_only` | **hard fail if true** |
| `before_ny_open` | hard fail if true, unless `exceptional_context` is true |
| `entering_because_missed` | **hard fail if true** |
| `not_already_played_out` | **hard fail if false** |

See `data/setups/example_setup.json` (passes) and
`data/setups/bad_setup_2m_chase.json` (every hard fail) for templates.

## Note on risk caps vs NQ

With the spec'd caps ($80–100) and NQ at $20/point, even an A-setup with a
normal stop exceeds the cap — the governor will push you to **MNQ** micros. That
is intended: survival over passing the account fast. Adjust caps in
`config/risk_tiers.yaml` if your account warrants it.

## Layout

```
config/
  rules.yaml         # source of truth: scoring, hard fails, grades
  instruments.yaml   # $ per point per instrument
  risk_tiers.yaml    # risk caps by drawdown buffer + grade multipliers
data/
  trades.json        # your journal (starts empty)
  setups/            # setup JSON templates
src/
  cli.py             # entrypoint: gate / log / review
  scorer.py          # A-setup scoring + hard fails
  risk.py            # risk governor
  journal.py         # trade records
  review.py          # weekly aggregation
reviews/weekly/      # generated reviews
tests/test_gate.py
```

## Next phases (not built yet)

- **Signal layer (Pine Script v6):** SMT divergence NQ/ES/YM + FVG/IFVG marker +
  session blackouts + confluence alert, pushing to a webhook.
- Screenshot/voice journal parser (LLM-assisted).
- Streamlit dashboard over `trades.json`.
