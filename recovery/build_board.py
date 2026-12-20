"""Validate the frozen 50 trials and rebuild the independent static leaderboard."""
import json
from pathlib import Path

import arb
from cohort_run import LOCAL, COHORT, RATES
from report import render

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"


def validate(rows):
    panel = {}
    for row in rows:
        model = row["model"]
        name = row["case"]
        assert model in LOCAL + COHORT and name in arb.CASES
        assert row["backend"] == ("mlx" if model in LOCAL else RATES[model].provider)
        assert name not in panel.setdefault(model, {})
        actions = [a for trace in row["traces"] for a in trace[::2]]
        assert len(actions) == len(row["usage"])
        assert set(actions) <= {"check", "retry", "retry_new", "escalate", "stop", "limit", "invalid"}
        decisions = iter(actions)
        replay = arb.simulate(name, policy=lambda event: next(decisions))
        assert all(row[key] == value for key, value in replay.items())
        panel[model][name] = row
    assert len(panel) == 10 and len(rows) == 50
    return panel


def build():
    rows = list(map(json.loads, (DOCS / "recovery-sample.jsonl").read_text().splitlines()))
    panel = validate(rows)
    board = DOCS / "recovery"
    board.mkdir(exist_ok=True)
    scores = {m: sum(r["passed"] for r in cases.values()) for m, cases in panel.items()}
    table = []
    for model in sorted(panel, key=lambda m: (-scores[m], m.lower())):
        cases = [panel[model][case] for case in arb.CASES]
        link = model + ".html"
        (board / link).write_text(render(cases, model))
        backend = "Local" if model in LOCAL else "Cloud"
        score = scores[model]
        rank = 1 + sum(s > score for s in scores.values())
        cells = []
        for r in cases:
            actions = [a for trace in r["traces"] for a in trace[::2]]
            label = ("Pass" if r["passed"] else "Limit" if "limit" in actions else
                     "Invalid" if "invalid" in actions else "Double" if r["total_eur"] > 50 else
                     "Unpaid" if not r["total_eur"] else "Policy")
            cells.append(f'<td><a class="{label}" href="{link}#{r["case"]}">{label}</a></td>')
        doubles = sum(r["total_eur"] > 50 for r in cases)
        missed = sum(r["total_eur"] == 0 for r in cases)
        print(model, score, doubles, missed)
        table.append(f'<tr data-group="{backend}"><td>{rank}</td><th scope="row">'
                     f'<a href="{link}">{model}</a><small>{backend}</small></th>'
                     f'<td><b>{score}/5</b></td>{"".join(cells)}<td>{doubles}</td><td>{missed}</td></tr>')
    template = (ROOT / "recovery/board.in").read_text()
    (board / "index.html").write_text(template.replace("<!--ROWS-->", "\n".join(table)))


if __name__ == "__main__":
    build()
