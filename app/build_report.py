"""Build a self-contained inspection backtest from held-out scores."""

import json
from pathlib import Path

import pandas as pd

from predictive_maintenance.labels import HORIZON
from predictive_maintenance.planner import select


def report_data(scores, failures):
    records = []
    for i, (time, frame) in enumerate(scores.groupby("datetime")):
        fleet = frame.set_index("machineID")
        if len(fleet) != 100 or not fleet.index.is_unique:
            raise ValueError("Expected 100 unique machines")
        model, _ = select(fleet.model.to_dict(), 10, i)
        original, _ = select(fleet.original.to_dict(), 10, i)
        vibration, _ = select(fleet.vibration.to_dict(), 10, i)
        rotations = [select(fleet.model.to_dict(), n, i)[1] for n in range(1, 11)]
        events = failures[(failures.datetime > time) & (failures.datetime <= time + HORIZON)]
        first = events.groupby("machineID").datetime.min()
        records.append(dict(date=time.strftime("%d.%m"), model=model, original=original, vibration=vibration,
                            rotations=rotations, failed=first.dt.strftime("%d.%m %H:%M").to_dict()))
    return records


def main():
    def read(name):
        return pd.read_csv(Path("data/processed") / name, parse_dates=["datetime"])

    records = report_data(read("scores.csv"), read("failures.csv"))
    template = Path("app/report.html").read_text()
    payload = json.dumps(records).replace("<", "&lt;")
    Path("backtest.html").write_text(template.replace("{{records}}", payload))


if __name__ == "__main__":
    main()
