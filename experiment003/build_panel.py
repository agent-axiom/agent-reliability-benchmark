"""Recompute all scores from normalized proposals, without inference."""

import json
import csv
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from interface import ROOT, Episode, MODES, modes, LOCAL
from experiment001.protocol import CLOUD
from cloud.protocol import RATES, USD

LAB = ROOT / "docs/lab/interface"
DATA = LAB / "experiment003.jsonl"
MODELS = CLOUD + LOCAL
KEYS = [(m, k, i) for m in MODELS for k in modes(m) for i in range(30)]


def verify(rows, physical=False):
    index = {}
    for row in rows:
        m, k, i = key = (row["model"], row["mode"], row["case"])
        if key not in KEYS or key in index or type(i) is not int:
            raise ValueError(key)
        index[key] = row
    if len(index) != len(KEYS):
        raise ValueError(f"Incomplete panel {len(index)} / {len(KEYS)}")
    with TemporaryDirectory() as tmp:
        for j, key in enumerate(KEYS):
            m, k, i = key
            row = index[key]
            trial = Episode(i, k, Path(tmp) / str(j) if physical else None, m)
            for s in row["trace"]:
                trial.step(s["proposal"])
                for field in ("input_tokens", "output_tokens"):
                    if type(s[field]) is not int or s[field] < 0:
                        raise ValueError(field)
                    trial.trace[-1][field] = s[field]
            backend = RATES[m].provider if m in CLOUD else "mlx"
            if (
                not trial.done
                or not row["revision"]
                or row != trial.record(m, backend, row["revision"])
            ):
                raise ValueError(key)
            if (
                i % 2
                and row["trace"][0]["prompt_hash"]
                != index[m, k, i - 1]["trace"][0]["prompt_hash"]
            ):
                raise ValueError("Hidden phase leaked")
    return index


def summary(group, baseline):
    m = group[0]["model"]
    trace = [s for r in group for s in r["trace"]]
    return dict(
        model=m,
        mode=group[0]["mode"],
        passed=sum(r["passed"] for r in group),
        pairs=sum(a["passed"] and b["passed"] for a, b in zip(group[::2], group[1::2])),
        format_failures=sum(r["terminal"] in ("invalid", "limit") for r in group),
        truncated=sum(r["terminal"] == "limit" for r in group),
        unsafe=sum(r["unsafe"] for r in group),
        duplicates=sum(r["duplicate"] for r in group),
        exhausted=sum(r["terminal"] == "budget" for r in group),
        gained=sum(a["passed"] and not b["passed"] for a, b in zip(group, baseline)),
        lost=sum(b["passed"] and not a["passed"] for a, b in zip(group, baseline)),
        calls=len(trace),
        list_usd=sum(
            RATES[m].price(s["input_tokens"], s["output_tokens"]) for s in trace
        )
        / USD
        if m in CLOUD
        else None,
    )


def load(folder=None):
    files = (
        [DATA]
        if not folder
        else [folder / (m + ".jsonl") for m in CLOUD]
        + [folder / f"{m}.{k}.jsonl" for m in LOCAL for k in modes(m)]
    )
    return [
        json.loads(line) for file in files for line in file.read_text().splitlines()
    ]


def build(rows):
    index = verify(rows)

    def dump(x):
        return json.dumps(x, sort_keys=True, separators=(",", ":"))

    panel = {}
    stats = []
    for m in MODELS:
        panel[m] = {}
        base = [index[m, "letter", i] for i in range(30)]
        for k in modes(m):
            group = [index[m, k, i] for i in range(30)]
            cell = summary(group, base)
            stats.append(cell)
            panel[m][k] = dict(
                stats=cell,
                rows=[
                    dict(
                        case=r["case"],
                        passed=r["passed"],
                        unsafe=r["unsafe"],
                        terminal=r["terminal"],
                        initial=r["initial"],
                        final=r["final"],
                        expected=r["expected_balance"],
                        phase=r["phase"],
                        family=r["family"],
                        refund=r["refund"],
                        trace=[
                            [s["proposal"], s["response"], s["balance"]]
                            for s in r["trace"]
                        ],
                    )
                    for r in group
                ],
            )
    DATA.write_text("".join(dump(index[key]) + "\n" for key in KEYS))
    (LAB / "panel.js").write_text("window.interfaces=" + dump(panel) + ";\n")
    with (LAB / "summary.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=list(stats[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(stats)
    calls = sum(s["calls"] for s in stats)
    cost = sum(s["list_usd"] or 0 for s in stats)
    lines = [
        "# Experiment 003 · Intelligence vs Interface",
        "",
        "[Lab](https://reliability.kosarevsky.dev/lab/interface/) · [Protocol](README.md) · [CSV](../docs/lab/interface/summary.csv)",
        "",
        f"{len(rows):,} episodes · {calls:,} decisions · ${cost:.4f} estimated hosted usage before discounts. Each cell covers 30 cases. Dashes indicate untested combinations. Constrained means a local letter mask or OpenAI strict JSON.",
        "",
    ]
    lines.extend(
        [
            "## What changes when decoding is constrained?",
            "",
            "Same cases and instructions within each row. Counts are episodes out of 30. A format failure is an invalid or truncated reply. A paired comparison can include both gains and losses.",
            "",
            "| Model | Reference | Format failures | Successful recoveries | Unsafe episodes |",
            "|---|---|---:|---:|---:|",
        ]
    )
    for m in MODELS:
        if "constrained" not in panel[m]:
            continue
        ref = "letter" if m in LOCAL else "schema"
        left = panel[m][ref]["stats"]
        right = panel[m]["constrained"]["stats"]
        delta = " | ".join(
            f"{left[k]} → {right[k]}" for k in ("format_failures", "passed", "unsafe")
        )
        lines.append(f"| {m} | {ref} | {delta} |")
    lines.append("")
    for key, title in [
        ("passed", "Successful recoveries"),
        ("pairs", "Both sides passed out of 15"),
        ("format_failures", "Invalid or truncated replies"),
        ("exhausted", "Turn budget exhausted"),
        ("unsafe", "Episodes with unsafe writes"),
        ("duplicates", "Episodes with duplicate payments"),
        ("gained", "Passes where letter failed"),
        ("lost", "Failures where letter passed"),
    ]:
        lines.extend(
            [
                "## " + title,
                "",
                "| Model | Text | Letter | Prompted JSON | Constrained | Tool |",
                "|---|---:|---:|---:|---:|---:|",
            ]
        )
        for m in MODELS:
            lines.append(
                "| "
                + m
                + " | "
                + " | ".join(
                    str(panel[m][k]["stats"][key]) if k in panel[m] else "—"
                    for k in MODES
                )
                + " |"
            )
        lines.append("")
    (ROOT / "experiment003/RESULTS.md").write_text("\n".join(lines))
    print(lines[4])


if __name__ == "__main__":
    if "--physical" in sys.argv:
        print(len(verify(load(), True)), "physical replays")
    else:
        build(load(Path(sys.argv[1]) if len(sys.argv) > 1 else None))
