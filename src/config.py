"""Config + path helpers. All YAML lives in config/, all data in data/."""
from __future__ import annotations

import json
from pathlib import Path

try:
    import yaml
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "PyYAML is required. Install it with:  pip install -r requirements.txt"
    ) from exc

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
DATA_DIR = ROOT / "data"
TRADES_FILE = DATA_DIR / "trades.json"


def load_yaml(name: str) -> dict:
    """Load a YAML file from config/ by filename (e.g. 'rules.yaml')."""
    path = CONFIG_DIR / name
    with path.open() as fh:
        return yaml.safe_load(fh)


def load_rules() -> dict:
    return load_yaml("rules.yaml")


def load_instruments() -> dict:
    return load_yaml("instruments.yaml")["instruments"]


def load_risk_tiers() -> dict:
    return load_yaml("risk_tiers.yaml")


def load_trades() -> list[dict]:
    if not TRADES_FILE.exists():
        return []
    text = TRADES_FILE.read_text().strip()
    if not text:
        return []
    return json.loads(text)


def save_trades(trades: list[dict]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    TRADES_FILE.write_text(json.dumps(trades, indent=2) + "\n")
