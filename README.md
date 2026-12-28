# Predictive Maintenance

Which two machines should a technician inspect this morning? At 08:00 each day, a Random Forest ranks 100 machines by their risk of failure over the next 24 hours. The planner selects as many machines as the technician can inspect.

Download the [interactive backtest](backtest.html) and open it in a browser to try daily limits from 1 to 10 machines. The [six-pump demo](planner.html) illustrates the scheduling logic with synthetic data. Both reports run offline.

## Results

With two inspections per day, the model using sensor readings, error logs, and maintenance history selected **122 of 168 failure cases**, counting each machine once per day. The sensor-only model selected 45.

| Selection method | Failure cases covered | Recall |
| --- | ---: | ---: |
| Random Forest with error and maintenance history | 122 / 168 | 72.6% |
| Random Forest with sensor readings only | 45 / 168 | 26.8% |
| Highest current vibration | 16 / 168 | 9.5% |
| Round-robin inspection | 2 / 168 | 1.2% |

The model missed 46 failure cases. Of the 182 inspection slots it assigned, 122 corresponded to a failure in the following 24 hours, giving **67.0% precision**.

### How to read the report

The inspection list shows what the technician would have seen at 08:00. The outcome column shows what the failure log recorded afterward. For example, on October 1, the model selected M092 and M084. Both had a failure at 06:00 on October 2, 22 hours after selection. Three other machines also failed during that window.

Each method uses the same daily inspection limit. Round-robin selection follows machine ID order and resumes where it stopped the previous day. Changing the limit also changes which machines come up for inspection on each day.

## Backtest design

The [Microsoft Azure Predictive Maintenance dataset](https://www.kaggle.com/datasets/arnabbiswas1/microsoft-azure-predictive-maintenance) contains hourly sensor readings and event logs. All times follow the source dataset.

| Split | Decision dates in 2015 | Machine-days | Positive cases |
| --- | --- | ---: | ---: |
| Train | January 2 through September 29 | 27,100 | 528 |
| Test | October 1 through December 30 | 9,100 | 168 |

September 30 is excluded because its 24-hour target window reaches the start of the test period. The final incomplete observation window is also excluded.

- **Target** — A machine-day is positive if any component fails after the decision time and up to 24 hours later. Multiple failures on the same machine in that window count once.
- **Sensor features** — Voltage, rotation speed, pressure, and vibration at 08:00, plus their trailing 6-hour and 24-hour means including the current reading.
- **History features** — Counts for five error types over the preceding 24 hours and hours since the last service for each of four components. Missing service history is encoded as `-1`. Only records available by the decision time are used.

### Limitations

The backtest measures how often a machine appeared on the inspection list before a recorded failure. It cannot establish how many failures an inspection would prevent. Both models were evaluated on the same 91 days, and the earlier results were known during development. Independent validation requires a fresh period. Most failures in this dataset were logged at 06:00, so the results may differ under other reporting schedules.

## Reproduce the backtest

Save the [dataset ZIP](https://www.kaggle.com/datasets/arnabbiswas1/microsoft-azure-predictive-maintenance) as `data/raw/azure.zip`. Run these commands from the repository root on macOS or Linux with Python 3.11 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-train.txt
export PYTHONPATH=src
python -m predictive_maintenance.benchmark
python app/build_report.py
python -m unittest discover -s tests -v
```

The benchmark writes daily scores and failure records to `data/processed/`. The report builder reads those files and generates `backtest.html`.

## Run the synthetic demo

The demo uses Python 3.9 or later and the standard library. Choose a daily limit of one to six pumps in [Maintenance Planner](planner.html). The planner compares the pumps with the highest vibration in mm/s against a fixed rotation. Machine ID breaks ties. The [readings](examples/fleet.csv) and [failure log](examples/fleet_failures.csv) are synthetic.

Rebuild the demo from the repository root.

```bash
PYTHONPATH=src python3 app/build_demo.py
```

## Label your own sensor readings

Both CSV files must include `machine_id` and `time`. Use ISO 8601 timestamps with a UTC offset and one row per failure in the event log. Set `--observed-until` to the last instant for which the log is complete across all machines.

```bash
PYTHONPATH=src python3 -m predictive_maintenance examples/readings.csv examples/failures.csv --observed-until 2026-01-03T00:00:00Z
```

The command preserves the sensor columns, appends `failure_24h`, and writes the resulting CSV to standard output.

| Label | Meaning |
| --- | --- |
| `1` | The machine failed within the following 24 hours. |
| `0` | The full 24 hours were observed without a recorded failure. |
| Blank | Follow-up ended early with no recorded failure. Exclude this row from training and evaluation. |

## Project structure

| Path | Purpose |
| --- | --- |
| [labels.py](src/predictive_maintenance/labels.py) | Find the next failure for each machine and assign targets. |
| [CLI](src/predictive_maintenance/__main__.py) | Read sensor and event CSV files and output labeled rows. |
| [history.py](src/predictive_maintenance/history.py) | Build error and maintenance features at each decision time. |
| [benchmark.py](src/predictive_maintenance/benchmark.py) | Train and evaluate both Random Forest models. |
| [planner.py](src/predictive_maintenance/planner.py) | Rank machines and compare daily inspection policies. |
| [app](app) | Build the two offline HTML reports. |
| [examples](examples) | Provide synthetic input files. |
| [tests](tests) | Check time boundaries, machine isolation, feature calculations, and inspection limits. |

## License

The project code and documentation are licensed under the [MIT License](LICENSE). The Microsoft Azure Predictive Maintenance dataset remains subject to its own terms.
