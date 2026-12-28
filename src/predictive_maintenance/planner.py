"""Compare daily inspection policies on a fixed fleet with complete snapshots."""

from dataclasses import dataclass
from datetime import datetime
from math import isfinite
from typing import Mapping

from .labels import FailureLog, HORIZON


@dataclass(frozen=True)
class Plan:
    time: datetime
    priority: tuple[str, ...]
    rotation: tuple[str, ...]
    failed: frozenset[str]


def select(scores: Mapping[str, float], limit: int, day: int):
    """Use only the current snapshot and rotation index, never outcomes."""
    fleet = sorted(scores)
    if not 1 <= limit <= len(fleet) or day < 0:
        raise ValueError("Invalid inspection limit or day")
    if not all(isfinite(value) for value in scores.values()):
        raise ValueError("Missing or non-finite score")
    ranked = sorted(fleet, key=lambda machine: -scores[machine])
    offset = day * limit % len(fleet)
    rotation = (fleet[offset:] + fleet[:offset])[:limit]
    return tuple(ranked[:limit]), tuple(rotation)


def backtest(snapshots: Mapping[datetime, Mapping[str, float]],
             log: FailureLog, limit: int) -> list[Plan]:
    """Skip incomplete outcomes for both policies, including known early failures."""
    times = sorted(snapshots)
    plans = []
    for day, time in enumerate(times):
        scores = snapshots[time]
        if day and time - times[day - 1] != HORIZON:
            raise ValueError("Expected consecutive daily snapshots")
        if scores.keys() != snapshots[times[0]].keys():
            raise ValueError("Expected the same fleet every day")
        priority, rotation = select(scores, limit, day)
        if time + HORIZON > log.observed_until:
            break
        failed = frozenset(m for m in scores if log.target(m, time))
        plans.append(Plan(time, priority, rotation, failed))
    return plans
