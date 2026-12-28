"""Construct targets from an independently recorded failure log."""

from bisect import bisect_right
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Iterable, Optional

HORIZON = timedelta(hours=24)


class FailureLog:
    """Events for machines under continuous observation through a shared cutoff."""

    def __init__(self, events: Iterable[tuple[str, datetime]], observed_until: datetime):
        self.observed_until = observed_until
        self._times: dict[str, list[datetime]] = defaultdict(list)
        for machine, time in events:
            if time > observed_until:
                raise ValueError("Failure occurs after observation cutoff")
            self._times[machine].append(time)
        for times in self._times.values():
            times.sort()

    def target(self, machine: str, time: datetime) -> Optional[int]:
        """Return 1 for a failure in (time, time + 24h], 0 if clear, None if unknown."""
        if time > self.observed_until:
            raise ValueError("Reading occurs after observation cutoff")
        times = self._times.get(machine, [])
        index = bisect_right(times, time)
        end = time + HORIZON
        if index < len(times) and times[index] <= end:
            return 1
        return 0 if end <= self.observed_until else None
