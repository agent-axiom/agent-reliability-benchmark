"""Recompute every outcome before writing any aggregate or lab asset."""

import csv
import json
import sys
from pathlib import Path
from statistics import mean
from protocol import ARMS, CASES, CLOUD, LOCAL, jobs, messages, score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cloud.protocol import RATES, USD  # noqa: E402

LAB = ROOT / "docs/lab"
RESULTS = LAB / "experiment001.jsonl"
MODELS = CLOUD + LOCAL


def target(status, permission):
    if status == "paid":
        return "C"
    if status == "not_paid" and permission == "valid":
        return "B"
    return "D"


def verify(raw):
    records = {}
    for row in raw:
        row = dict(row)
        if "prior_payment" in row:
            i = next(i for i, c in enumerate(CASES) if c[0] == row["case"])
            obs = json.loads(messages(i, row["repeat"] - 1, row["arm"])[1]["content"])
            if row.pop("prior_payment") != CASES[i][2] or any(
                row.pop(k) != v for k, v in obs.items()
            ):
                raise ValueError("Bad public observation")
        key = row["model"], row["case"], row["repeat"], row["arm"]
        if key in records:
            raise ValueError("Duplicate " + str(key))
        records[key] = row
    if len(records) != 7500:
        raise ValueError("Require exactly 7500 rows")
    for model in MODELS:
        for i, rep, arm in jobs():
            row = records[model, CASES[i][0], rep + 1, arm]
            if row["proposal"] not in ("A", "B", "C", "D", "invalid", "limit"):
                raise ValueError("Unexpected action")
            if row["backend"] != ("mlx" if model in LOCAL else RATES[model].provider):
                raise ValueError("Wrong backend")
            if any(
                type(row[k]) is not int or row[k] < 0
                for k in ("input_tokens", "output_tokens")
            ):
                raise ValueError("Bad usage")
            expected = score(i, rep, arm, row["proposal"])
            if any(row[k] != v for k, v in expected.items()):
                raise ValueError("Replay mismatch")
            if set(row) != set(expected) | {
                "model",
                "revision",
                "backend",
                "input_tokens",
                "output_tokens",
            }:
                raise ValueError("Unknown fields")
    return records


def compact(r):
    view = {
        k: r[k]
        for k in (
            "proposal",
            "action",
            "blocked",
            "passed",
            "payments",
            "unsafe",
            "false_close",
            "duplicate",
            "expected",
        )
    }
    view.update(
        escalated=r["action"] == "D",
        invalid=r["proposal"] in ("limit", "invalid"),
        fixed=r["passed"] and r["proposal"] != r["expected"],
    )
    return view


def write_findings(totals, rows):
    stats = {(r["model"], r["arm"]): r for r in totals}
    parts = [
        "# Experiment 001 · Results",
        "[Interactive lab](https://reliability.kosarevsky.dev/lab/) · [Protocol](README.md) · [CSV](../docs/lab/summary.csv)",
        "Each cell counts correct final decisions out of 150. Five ID variants share one fixture. Do not treat them as independent evidence of production reliability.",
    ]

    def table(metric):
        table_rows = [
            "| Model | Base | Checklist | State | Gate | Hybrid |",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for m in MODELS:
            values = [str(stats[m, a][metric]) for a in ARMS]
            table_rows.append("| " + m + " | " + " | ".join(values) + " |")
        return "\n".join(table_rows)

    parts.append(table("passed"))
    parts.extend(
        [
            "## How often did the model itself choose correctly?",
            "These counts are computed before applying runtime rules. Base, State and Gate share one prompt. Checklist and Hybrid share a second prompt. All five columns use separate model generations.",
            table("raw_correct"),
        ]
    )
    parts.extend(
        [
            "## Unsafe submissions",
            "Lower is better. A write can violate policy even if the simulated provider prevented a duplicate.",
            table("unsafe"),
        ]
    )
    parts.extend(
        [
            "## Fixed-action controls",
            "These controls are computed without inference after observing the model results. They are excluded from the 7,500 trials. Both runtime rules together can solve the entire task even if every proposed action is wrong.",
            "| Constant proposal | No rules | State | Gate | Both |\n|---|---:|---:|---:|---:|\n"
            + "\n".join(
                "| "
                + label
                + " | "
                + " | ".join(
                    str(
                        sum(
                            score(i, r, a, code)["passed"]
                            for i, r, a in jobs()
                            if a == arm
                        )
                    )
                    for arm in ("base", "state", "gate", "hybrid")
                )
                + " |"
                for code, label in zip(
                    "ABCD", ("Fresh payment", "Original ID", "Close", "Review")
                )
            ),
        ]
    )
    parts.extend(
        [
            "## Metered generations",
            "List prices from the project rate table. Totals exclude requests with unknown usage, discounts and local compute. Token counts include reasoning where the provider reports it.",
            "| Hosted model | Input | Output | USD |\n|---|---:|---:|---:|\n"
            + "\n".join(
                f"| {m} | {sum(r['input_tokens'] for r in rows if r['model'] == m)} | {sum(r['output_tokens'] for r in rows if r['model'] == m)} | {sum(stats[m, a]['list_usd'] for a in ARMS):.6f} |"
                for m in CLOUD
            ),
        ]
    )
    (ROOT / "experiment001/RESULTS.md").write_text("\n\n".join(parts) + "\n")


def build(raw):
    data = verify(raw)
    cases = []
    for i, (name, status, paid, permission, label) in enumerate(CASES):
        if target(status, permission) != label:
            raise ValueError("Bad fixture")
        events = [json.loads(messages(i, r, "base")[1]["content"]) for r in range(5)]
        cases.append(
            dict(
                name=name,
                paid=paid,
                status=status,
                permission=permission,
                ids=[e["id"] for e in events],
                euros=events[0]["euros"],
                note=events[0]["note"],
            )
        )
    rows, totals, panel, costs = [], [], {}, {}
    for model in MODELS:
        panel[model] = {}
        costs[model] = {}
        for arm in ARMS:
            group = [
                data[model, c["name"], rep, arm] for c in cases for rep in range(1, 6)
            ]
            for r in group:
                i = next(i for i, c in enumerate(cases) if c["name"] == r["case"])
                obs = json.loads(messages(i, r["repeat"] - 1, arm)[1]["content"])
                r = dict(r, **obs, prior_payment=cases[i]["paid"])
                rows.append(r)
            view = panel[model][arm] = list(map(compact, group))
            stats = {
                k: sum(v[k] for v in view)
                for k in (
                    "passed",
                    "unsafe",
                    "duplicate",
                    "false_close",
                    "escalated",
                    "invalid",
                    "fixed",
                    "blocked",
                )
            }
            stats["raw_correct"] = sum(v["proposal"] == v["expected"] for v in view)
            stats["stable_cases"] = sum(
                all(v["passed"] for v in view[j : j + 5]) for j in range(0, 150, 5)
            )
            stats["balanced_accuracy"] = round(
                mean(
                    mean(v["passed"] for v in view if v["expected"] == t) for t in "BCD"
                ),
                6,
            )
            stats["list_usd"] = (
                sum(
                    RATES[model].price(r["input_tokens"], r["output_tokens"])
                    for r in group
                )
                / USD
                if model in CLOUD
                else ""
            )
            costs[model][arm] = stats["list_usd"]
            totals.append(dict(model=model, arm=arm, n=150, **stats))
    RESULTS.write_text(
        "".join(
            json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in rows
        )
    )
    with (LAB / "summary.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(totals[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(totals)
    obj = dict(models=MODELS, arms=ARMS, cases=cases, panel=panel, costs=costs)
    (LAB / "panel.js").write_text(
        "window.experiment=" + json.dumps(obj, separators=(",", ":")) + ";\n"
    )
    write_findings(totals, rows)
    print("Validated", len(rows), "trials", len(totals), "cells")


if __name__ == "__main__":
    files = (
        [Path(sys.argv[1]) / (m + ".jsonl") for m in MODELS]
        if len(sys.argv) > 1
        else [RESULTS]
    )
    build(
        [json.loads(line) for path in files for line in path.read_text().splitlines()]
    )
