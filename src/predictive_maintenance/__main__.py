"""Append the failure target to a sensor CSV and stream it to standard output."""

import argparse
import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

from .labels import FailureLog


def timestamp(value: str) -> datetime:
    if value.endswith("Z"):
        value = value[:-1] + "+00:00"
    parsed = datetime.fromisoformat(value)
    if parsed.tzinfo is None:
        raise ValueError("Timestamp requires a UTC offset")
    return parsed.astimezone(timezone.utc)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("readings", type=Path)
    parser.add_argument("failures", type=Path)
    parser.add_argument("--observed-until", type=timestamp, required=True)
    args = parser.parse_args()

    with args.failures.open(newline="", encoding="utf-8") as source:
        events = ((r["machine_id"], timestamp(r["time"])) for r in csv.DictReader(source))
        log = FailureLog(events, args.observed_until)

    with args.readings.open(newline="", encoding="utf-8") as source:
        rows = csv.DictReader(source)
        fields = rows.fieldnames or []
        if not {"machine_id", "time"}.issubset(fields) or "failure_24h" in fields:
            parser.error("Expected unlabeled readings with machine_id and time")
        writer = csv.DictWriter(sys.stdout, fieldnames=[*fields, "failure_24h"])
        writer.writeheader()
        for row in rows:
            row["failure_24h"] = log.target(row["machine_id"], timestamp(row["time"]))
            writer.writerow(row)


if __name__ == "__main__":
    main()
