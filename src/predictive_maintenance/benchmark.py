"""Fixed daily backtest on the Azure PdM archive. Times follow the source clock."""

from pathlib import Path
from zipfile import ZipFile

import pandas as pd
from sklearn.ensemble import RandomForestClassifier

from .history import add_history
from .labels import FailureLog, HORIZON
from .planner import backtest

SPLIT = pd.Timestamp("2015-10-01 08:00")
SENSORS = ["volt", "rotate", "pressure", "vibration"]
DATA = Path("data")


def read_archive(path):
    with ZipFile(path) as archive:
        def read(name):
            with archive.open(f"PdM_{name}.csv") as source:
                frame = pd.read_csv(source, parse_dates=["datetime"])
            frame["machineID"] = frame.machineID.map("M{:03d}".format)
            return frame.sort_values(["machineID", "datetime"]).reset_index(drop=True)

        readings = read("telemetry")
        failures = read("failures")
        return readings, failures, read("errors"), read("maint")


def features(readings):
    """Use contiguous hourly histories ending at the daily decision timestamp."""
    grouped = readings.groupby("machineID")
    steps = grouped.datetime.diff().dropna()
    if not steps.eq(pd.Timedelta(hours=1)).all() or readings[SENSORS].isna().any().any():
        raise ValueError("Expected complete hourly telemetry")
    daily = readings.loc[readings.datetime.dt.hour == 8].copy()
    for hours in (6, 24):
        means = grouped[SENSORS].rolling(hours).mean().droplevel(0)
        daily = daily.join(means.add_suffix(f"_mean_{hours}h"))
    return daily.dropna().set_index(["datetime", "machineID"]).sort_index()


def score(x, log):
    times = x.index.get_level_values("datetime")
    train = x[times + HORIZON < SPLIT]
    test = x[(times >= SPLIT) & (times + HORIZON <= log.observed_until)]
    targets = [log.target(machine, time) for time, machine in train.index]
    model = RandomForestClassifier(n_estimators=120, min_samples_leaf=5,
                                   random_state=42, n_jobs=2)
    model.fit(train, targets)
    print("Train", len(train), "positive", sum(targets), "Test", len(test))
    return test[["vibration"]].assign(model=model.predict_proba(test)[:, 1])


def evaluate(scores, log):
    methods = {}
    for column in ("model", "vibration"):
        daily = scores[column].unstack().to_dict("index")
        plans = backtest(daily, log, 2)
        methods[column] = plans
    rows = []
    for model, vibration in zip(methods["model"], methods["vibration"]):
        rows.append(dict(day=model.time, model=model.priority, vibration=vibration.priority,
                         rotation=model.rotation, failed=sorted(model.failed)))
    return rows


def main():
    readings, failures, errors, maintenance = read_archive(DATA / "raw/azure.zip")
    events = list(zip(failures.machineID, failures.datetime))
    cutoff = readings.groupby("machineID").datetime.max().min()
    log = FailureLog(events, cutoff)
    daily = features(readings)
    baseline = score(daily, log)
    scores = score(add_history(daily, errors, maintenance), log)
    scores["original"] = baseline.model
    out = DATA / "processed"
    out.mkdir(exist_ok=True)
    scores.to_csv(out / "scores.csv")
    print("Original", sum(len(set(r["model"]).intersection(r["failed"]))
                          for r in evaluate(baseline, log)))
    rows = evaluate(scores, log)
    print("Days", len(rows), "affected machine-days", sum(len(r["failed"]) for r in rows))
    for method in ("model", "vibration", "rotation"):
        print(method, sum(len(set(r[method]).intersection(r["failed"])) for r in rows))
    failures.to_csv(out / "failures.csv", index=False)


if __name__ == "__main__":
    main()
