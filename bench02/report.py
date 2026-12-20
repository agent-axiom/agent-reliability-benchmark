"""Build the local comparison without client-side network requests."""

import argparse
import json
from .evaluate import HERE, ROOT, MODES, check
from .cases import load
from .protocol import dump
from .sensitivity import summarize as sensitivity
from .core import context, simulate


def build():
    cases = {c["id"]: c for c in load()}
    rows = [
        json.loads(line) for line in (HERE / "results.jsonl").read_text().splitlines()
    ]
    summary = json.loads((HERE / "summary.json").read_text())
    check(
        len(summary) == 6
        and len(rows) == 900
        and {(n, key) for n in summary for key in cases}
        == {(r["model"], r["id"]) for r in rows},
        "Incomplete report",
    )
    titles = json.loads((ROOT / "titles.ru.json").read_text())
    datasets = {}
    for name, record in summary.items():
        cache = {
            r["request"]: r
            for r in map(
                json.loads,
                (HERE / "evidence" / name / "responses.jsonl").read_text().splitlines(),
            )
        }
        panels = {}
        for row in rows:
            if row["model"] != name:
                continue
            answers = []
            c = cases[row["id"]]
            while True:
                observed, store = simulate(c, answers)
                if observed is not None:
                    break
                req = context(c, store)
                answers.append(cache[req]["answer"])
            check(all(row[k] == v for k, v in observed.items()), "Trace mismatch")
            panels[c["id"]] = dict(
                observed,
                previous=row.get("previous"),
                omitted_trailer=row["omitted_trailer"],
                events=store.events,
            )
        datasets[name] = dict(summary=record, cases=panels)
    obj = dict(
        models=datasets,
        budgets=sensitivity(HERE / "r1-ablation.jsonl"),
        cases={
            k: dict(
                id=k,
                task=c["task"],
                expected=c["expected"],
                family=c["family"],
                level=c["level"],
                panel=c["panel"],
                title=titles.get(c["pattern"], ""),
            )
            for k, c in cases.items()
        },
        modes=MODES,
    )
    return (
        (HERE / "report.in.html")
        .read_text()
        .replace("/*DATA*/null", dump(obj).replace("<", "\\u003c"))
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    report = build()
    dest = HERE / "report.html"
    if args.check:
        check(dest.read_text() == report, "Stale report")
    else:
        dest.write_text(report)
