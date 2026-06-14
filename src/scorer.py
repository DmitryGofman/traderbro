"""A-setup scorer. Applies the 100-point rubric and hard-fail rules from
config/rules.yaml to a setup description (a flat dict of boolean/value flags).
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class ScoreResult:
    score: int
    grade: str                       # "A" | "B" | "low" | "fail"
    hard_failed: bool
    hard_fail_reasons: list[str] = field(default_factory=list)
    section_scores: dict[str, int] = field(default_factory=dict)
    missing: list[str] = field(default_factory=list)   # flags that cost points

    @property
    def tradeable_live(self) -> bool:
        return not self.hard_failed and self.grade in ("A", "B")


def _grade_for(score: int, rules: dict) -> str:
    g = rules["grades"]
    if score >= g["A"]:
        return "A"
    if score >= g["B"]:
        return "B"
    if score >= g["low"]:
        return "low"
    return "fail"


def check_hard_fails(setup: dict, rules: dict) -> list[str]:
    """Return a list of triggered hard-fail messages (empty = clean)."""
    reasons: list[str] = []
    for hf in rules.get("hard_fails", []):
        flag = hf["when_flag"]
        actual = setup.get(flag)
        if actual is None:
            # Unknown flag is treated conservatively: if the rule fails on
            # False and the value is missing, surface it.
            actual = False
        if actual == hf["fail_when"]:
            also = hf.get("requires_also_false")
            if also is not None and setup.get(also):
                # The escape hatch is present (e.g. exceptional_context), skip.
                continue
            reasons.append(hf["message"])
    return reasons


def score_setup(setup: dict, rules: dict) -> ScoreResult:
    section_scores: dict[str, int] = {}
    missing: list[str] = []
    total = 0
    for section, items in rules["scoring"].items():
        sec_total = 0
        for flag, pts in items.items():
            if setup.get(flag):
                sec_total += pts
            else:
                missing.append(flag)
        section_scores[section] = sec_total
        total += sec_total

    hard_fail_reasons = check_hard_fails(setup, rules)
    hard_failed = bool(hard_fail_reasons)
    grade = "fail" if hard_failed else _grade_for(total, rules)

    return ScoreResult(
        score=total,
        grade=grade,
        hard_failed=hard_failed,
        hard_fail_reasons=hard_fail_reasons,
        section_scores=section_scores,
        missing=missing,
    )
