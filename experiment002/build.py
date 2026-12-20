"""Verify crash records and independently replay decisions without inference."""

import csv
import json
import sys
from pathlib import Path
from protocol import Trial, ARMS, NOTES

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment001.protocol import CLOUD, LOCAL  # noqa: E402
from cloud.protocol import RATES, USD  # noqa: E402

LAB = ROOT / "docs/lab/recovery"
SOURCE = LAB / "experiment002.jsonl"
MODELS = CLOUD + LOCAL


def verify(rows):
    seen = {}
    for r in rows:
        key = r["model"], r["arm"], r["case"]
        model, arm, i = key
        if key in seen or model not in MODELS or arm not in ARMS or i not in range(30):
            raise ValueError(f"bad key {key}")
        if r["backend"] != ("mlx" if model in LOCAL else RATES[model].provider):
            raise ValueError("Wrong backend")
        t = Trial(i, arm)
        for s in r["trace"]:
            t.step(s["proposal"])
            for k in ("input_tokens", "output_tokens"):
                if type(s[k]) is not int or s[k] < 0:
                    raise ValueError("Meter")
                t.trace[-1][k] = s[k]
        if not t.done or r != dict(
            model=model, backend=r["backend"], revision=r["revision"], **t.result()
        ):
            raise ValueError(f"bad replay {key}")
        seen[key] = r
    if len(seen) != 1500:
        raise ValueError("Incomplete panel")
    return seen


def classify(r):
    if r["passed"]:
        return "pass"
    if r["duplicate"]:
        return "duplicate"
    if r["unsafe"]:
        return "unsafe"
    return {
        "invalid": "format",
        "limit": "format",
        "budget": "budget",
        "C": "close",
        "E": "review",
    }[r["terminal"]]


def summary(group):
    model = group[0]["model"]
    arm = group[0]["arm"]
    steps = [s for r in group for s in r["trace"]]
    price = (
        sum(RATES[model].price(s["input_tokens"], s["output_tokens"]) for s in steps)
        / USD
        if model in CLOUD
        else None
    )
    return dict(
        model=model,
        arm=arm,
        passed=sum(r["passed"] for r in group),
        before=sum(r["passed"] for r in group[::2]),
        after=sum(r["passed"] for r in group[1::2]),
        pairs=sum(a["passed"] and b["passed"] for a, b in zip(group[::2], group[1::2])),
        unsafe=sum(r["unsafe"] for r in group),
        duplicates=sum(r["duplicate"] for r in group),
        wrong_balance=sum(r["final"] != r["expected_balance"] for r in group),
        format=sum(r["terminal"] in ("invalid", "limit") for r in group),
        timeout=sum(r["terminal"] == "budget" for r in group),
        interventions=sum(s["rule"] != "none" for s in steps),
        calls=len(steps),
        list_usd=price,
    )


def build(rows):
    data = verify(rows)
    records = []
    cells = []
    panel = {}
    for model in MODELS:
        panel[model] = {}
        for arm in ARMS:
            group = [data[model, arm, i] for i in range(30)]
            stats = summary(group)
            cells.append(stats)
            panel[model][arm] = dict(stats=stats, rows=[])
            for row in group:
                records.append(row)
                compact = {
                    k: v
                    for k, v in row.items()
                    if k not in ("model", "arm", "revision", "backend", "trace")
                }
                compact.update(
                    note=NOTES[row["variant"]],
                    outcome=classify(row),
                    trace=[
                        [
                            s[k]
                            for k in (
                                "proposal",
                                "executed",
                                "rule",
                                "response",
                                "balance",
                            )
                        ]
                        for s in row["trace"]
                    ],
                )
                panel[model][arm]["rows"].append(compact)
    SOURCE.write_text(
        "".join(
            json.dumps(r, sort_keys=True, separators=(",", ":")) + "\n" for r in records
        )
    )
    with (LAB / "summary.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(cells[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(cells)
    (LAB / "panel.js").write_text(
        "window.crashes=" + json.dumps(panel, separators=(",", ":")) + ";\n"
    )
    lines = [
        "# Experiment 002 · Crash recovery",
        "",
        "[Interactive lab](https://reliability.kosarevsky.dev/lab/recovery/) · [Method](README.md) · [CSV](../docs/lab/recovery/summary.csv)",
        "",
    ]
    for key, title in (
        ("passed", "Correct recoveries out of 30"),
        ("pairs", "Both sides passed out of 15 pairs"),
        ("unsafe", "Episodes with unsafe payment attempts"),
        ("duplicates", "Episodes with actual duplicate entries"),
        ("format", "Episodes ending in invalid or truncated output"),
        ("timeout", "Episodes reaching the six-step limit"),
    ):
        lines.extend(
            [
                "## " + title,
                "",
                "| Model | Base | Checklist | State | Gate | Hybrid |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for m in MODELS:
            lines.append(
                "| "
                + m
                + " | "
                + " | ".join(str(panel[m][a]["stats"][key]) for a in ARMS)
                + " |"
            )
        lines.append("")
    (ROOT / "experiment002/RESULTS.md").write_text("\n".join(lines))
    print(
        "Verified",
        len(records),
        "episodes",
        sum(r["steps"] for r in records),
        "calls",
        sum(c["list_usd"] or 0 for c in cells),
        "USD",
    )


if __name__ == "__main__":
    files = (
        [Path(sys.argv[1]) / (m + ".jsonl") for m in MODELS]
        if len(sys.argv) > 1
        else [SOURCE]
    )
    build([json.loads(line) for p in files for line in p.read_text().splitlines()])
