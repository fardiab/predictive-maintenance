"""Render the bundled synthetic scenario as a standalone offline page."""

import csv
from datetime import datetime
from html import escape
from pathlib import Path

from predictive_maintenance.labels import FailureLog, HORIZON
from predictive_maintenance.planner import backtest

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "examples"


def load_demo():
    with (DATA / "fleet.csv").open() as source:
        days = {}
        for row in csv.DictReader(source):
            time = datetime.fromisoformat(row.pop("time"))
            days[time] = {name: float(value) for name, value in row.items()}
    with (DATA / "fleet_failures.csv").open() as source:
        events = [(r["machine_id"], datetime.fromisoformat(r["time"]))
                  for r in csv.DictReader(source)]
    return days, events, FailureLog(events, datetime.fromisoformat("2026-01-08T08:00:00+00:00"))


def panel(days, events, log, limit):
    plans = backtest(days, log, limit)
    total = sum(len(p.failed) for p in plans)
    priority = sum(len(p.failed.intersection(p.priority)) for p in plans)
    rotation = sum(len(p.failed.intersection(p.rotation)) for p in plans)
    rows, comparisons = [], []
    for plan in plans:
        start = plan.time
        date = f"{start.day} yanvar"
        names = escape(", ".join(plan.priority))
        readings = " · ".join(f"{m} — {days[start][m]:.1f}" for m in plan.priority)
        outcomes = []
        for machine, time in sorted(events, key=lambda event: event[1]):
            if start < time <= start + HORIZON:
                match = "Səhər seçilmişdi" if machine in plan.priority else "Səhər seçilməmişdi"
                outcomes.append(
                    f"<strong>{escape(machine)} · {time.day} yanvar, {time:%H:%M}</strong>"
                    f"<span>{match}</span>"
                )
        result = "<br>".join(outcomes) or "Nasazlıq qeydə alınmadı"
        rows.append(
            f'<tr><td>{date}<span>{start:%H:%M}</span></td>'
            f'<td><strong>{names}</strong><span>{escape(readings)} mm/s</span></td>'
            f'<td>{result}</td></tr>'
        )
        comparisons.append(
            f"<tr><td>{date}</td><td>{names}</td>"
            f"<td>{escape(', '.join(plan.rotation))}</td></tr>"
        )
    return f"""
    <section id="plan{limit}">
      <h2>Ustanın gündəlik planı · {limit} nasos</h2>
      <p>Usta yalnız yaşıl sütundakı nasoslara baxır. Son sütunda demo jurnalında sonradan qeydə alınan hadisələr göstərilir. Məsələn, 1 yanvar sətri həmin gün saat 08:00-dan 2 yanvar saat 08:00-a
      qədər olan dövrü əhatə edir.</p>
      <div class="scroll"><table><thead><tr><th>Səhər planı</th>
      <th>Usta hansı nasoslara baxsın?</th><th>Sonrakı 24 saatda nə baş verdi?</th></tr></thead>
      <tbody>{''.join(rows)}</tbody></table></div>
      <h2>Neçə nasaz nasosu əvvəlcədən seçmişdik?</h2>
      <div class="stats"><article>Vibrasiyaya görə seçəndə<b>{priority} / {total}</b></article>
      <article>Adi növbə ilə getsəydik<b>{rotation} / {total}</b></article></div>
      <details><summary>Adi növbə ilə getsəydik, hansı nasoslara baxardıq?</summary>
      <p>Bu cədvəl yalnız müqayisə üçündür. Adi növbədə nasosları P01-dən başlayaraq
      nömrə sırası ilə seçirik. Ertəsi gün qaldığımız yerdən davam edirik.
      Hər iki halda həftəlik yoxlama sayı eynidir ({len(plans)*limit}).</p>
      <div class="scroll"><table><thead><tr><th>Gün</th><th>Ustanın planı</th>
      <th>Adi növbə ilə seçilsəydi</th></tr></thead>
      <tbody>{''.join(comparisons)}</tbody></table></div></details>
    </section>"""


def main():
    days, events, log = load_demo()
    controls, panels, rules = [], [], []
    for n in range(1, len(next(iter(days.values()))) + 1):
        checked = "checked" if n == 2 else ""
        controls.append(f'<input type="radio" name="budget" id="n{n}" {checked}>'
                        f'<label for="n{n}">{n}</label>')
        panels.append(panel(days, events, log, n))
        rules.append(f"#n{n}:checked ~ #plan{n} {{display:block}}")
    template = (ROOT / "app/template.html").read_text()
    page = template.replace("{{rules}}", "\n".join(rules))
    page = page.replace("{{controls}}", "".join(controls)).replace("{{panels}}", "".join(panels))
    (ROOT / "planner.html").write_text(page, encoding="utf-8")


if __name__ == "__main__":
    main()
