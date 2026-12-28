"""Per-machine historical signals. No event after a decision can enter its features."""

import numpy as np
import pandas as pd


def add_history(daily, errors, maintenance):
    result = daily.copy()
    for category, events, field, count in (
        ("error", errors, "errorID", 5), ("comp", maintenance, "comp", 4)
    ):
        groups = events.groupby(["machineID", field])
        for number in range(1, count + 1):
            label = f"{category}{number}"
            ages = pd.Series(index=daily.index, dtype=float)
            counts = pd.Series(0, index=daily.index)
            for machine, frame in daily.groupby(level="machineID"):
                key = (machine, label)
                if key not in groups.groups:
                    continue
                times = pd.DatetimeIndex(groups.get_group(key).datetime).sort_values()
                now = frame.index.get_level_values("datetime")
                end = times.searchsorted(now, side="right")
                if category == "error":
                    start = times.searchsorted(now - pd.Timedelta(hours=24), side="right")
                    counts.loc[frame.index] = end - start
                else:
                    hours = (now - times.take(np.maximum(end - 1, 0))).total_seconds() / 3600
                    ages.loc[frame.index] = np.where(end > 0, hours, -1)
            if category == "error":
                result[label + "_24h"] = counts
            else:
                result[label + "_hours_since_service"] = ages.fillna(-1)
    return result
