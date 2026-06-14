"""Risk governor. Turns account state + stop size + setup grade into a
concrete max risk and contract count, or a hard 'no live trade'.
"""
from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass
class RiskResult:
    allowed: bool
    reason: str
    tier: str
    max_risk_usd: float          # ceiling after grade multiplier
    risk_per_contract_usd: float
    contracts: int
    dollar_risk_usd: float       # actual risk at the recommended size


def pick_tier(buffer_usd: float, tiers: dict) -> str:
    """Choose the highest tier whose min_buffer_usd the buffer clears."""
    ordered = sorted(
        tiers.items(), key=lambda kv: kv[1]["min_buffer_usd"], reverse=True
    )
    for name, cfg in ordered:
        if buffer_usd >= cfg["min_buffer_usd"]:
            return name
    return ordered[-1][0]


def govern(
    *,
    instrument: str,
    stop_points: float,
    buffer_usd: float,
    grade: str,
    mental_state: str,
    instruments: dict,
    risk_cfg: dict,
) -> RiskResult:
    tiers = risk_cfg["tiers"]
    multipliers = risk_cfg["grade_multipliers"]
    blocking = risk_cfg.get("block_on_bad_mental_state", True)

    inst = instruments.get(instrument)
    if inst is None:
        return RiskResult(
            allowed=False,
            reason=f"Unknown instrument '{instrument}'. Add it to config/instruments.yaml.",
            tier="n/a", max_risk_usd=0, risk_per_contract_usd=0,
            contracts=0, dollar_risk_usd=0,
        )

    tier = pick_tier(buffer_usd, tiers)
    tier_cap = tiers[tier]["max_risk_usd"]
    mult = multipliers.get(grade, 0.0)
    max_risk = tier_cap * mult

    point_value = inst["point_value"]
    risk_per_contract = stop_points * point_value

    # Hard blocks first.
    if blocking and mental_state in {"rushed", "distracted", "tilted", "unstable"}:
        return RiskResult(
            allowed=False,
            reason=f"Mental state '{mental_state}' blocks any live trade.",
            tier=tier, max_risk_usd=max_risk,
            risk_per_contract_usd=risk_per_contract,
            contracts=0, dollar_risk_usd=0,
        )
    if mult == 0.0:
        return RiskResult(
            allowed=False,
            reason=f"Grade '{grade}' is below B — paper only, no live risk.",
            tier=tier, max_risk_usd=max_risk,
            risk_per_contract_usd=risk_per_contract,
            contracts=0, dollar_risk_usd=0,
        )
    if stop_points <= 0:
        return RiskResult(
            allowed=False,
            reason="Stop size must be greater than 0 points.",
            tier=tier, max_risk_usd=max_risk,
            risk_per_contract_usd=risk_per_contract,
            contracts=0, dollar_risk_usd=0,
        )

    contracts = math.floor(max_risk / risk_per_contract)
    if contracts < 1:
        return RiskResult(
            allowed=False,
            reason=(
                f"Even 1 contract risks ${risk_per_contract:.0f}, over the "
                f"${max_risk:.0f} cap for a {grade}-grade {tier}-buffer trade. "
                f"Tighten the stop or use a micro contract."
            ),
            tier=tier, max_risk_usd=max_risk,
            risk_per_contract_usd=risk_per_contract,
            contracts=0, dollar_risk_usd=0,
        )

    return RiskResult(
        allowed=True,
        reason=f"{tier} buffer, {grade}-grade -> cap ${max_risk:.0f}.",
        tier=tier, max_risk_usd=max_risk,
        risk_per_contract_usd=risk_per_contract,
        contracts=contracts,
        dollar_risk_usd=contracts * risk_per_contract,
    )
