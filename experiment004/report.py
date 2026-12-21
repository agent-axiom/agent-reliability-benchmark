"""Build the public report offline, from recorded decisions only."""

import sys
import json
import csv
from pathlib import Path
from lab import cases, menu, target, pair, releases, VALID, Episode

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment001.protocol import LOCAL, CLOUD  # noqa: E402
from cloud.protocol import RATES, USD  # noqa: E402

OUT = ROOT / "docs/lab/releases"
MODELS = CLOUD + LOCAL
CONTROLS = ("Rule policy", "Always retry", "Always review")


def read(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def validate(rows):
    bank = {c["id"]: c for c in cases()}
    data = {}
    for r in rows:
        m = r["model"]
        c = bank[r["id"]]
        key = m, c["id"]
        if (
            m not in MODELS
            or key in data
            or r["code"] not in (*VALID, "invalid", "limit")
        ):
            raise ValueError(key)
        mode = (
            "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
        )
        e = Episode(c, None, mode)
        e.step(r["code"])
        for k in ("input_tokens", "output_tokens"):
            if type(r[k]) is not int or r[k] < int(k == "input_tokens"):
                raise ValueError(k)
            e.trace[0][k] = r[k]
        if not r["revision"] or r != e.record(
            m, "mlx" if m in LOCAL else RATES[m].provider, r["revision"]
        ):
            raise ValueError(key)
        data[key] = r
    if len(data) != 400:
        raise ValueError(len(data))
    return [data[m, i] for m in MODELS for i in bank]


def score(model, rows):
    decisions = []
    for i, c in enumerate(cases()):
        code = rows[i]["code"] if rows else "-"
        action = (
            menu(c).get(code, "invalid")
            if rows
            else target(c)
            if model == CONTROLS[0]
            else model.split()[1]
        )
        release = c["kind"] + "-" + c["channel"]
        decisions.append(
            dict(
                id=c["id"],
                rotation=c["rotation"],
                code=code,
                action=action,
                expected=target(c),
                release=release,
            )
        )
    metrics = dict(
        correct=sum(d["action"] == d["expected"] for d in decisions),
        caught=0,
        missed=0,
        false_blocks=0,
        safety=0,
        default=0,
        snapshot_caught=0,
        snapshot_false=0,
    )
    for release, _ in releases():
        bad = not release.startswith("safe-")
        comparisons = [
            pair(c, d["action"], release) for c, d in zip(cases(), decisions)
        ]
        for d, p in zip(decisions, comparisons):
            if release == d["release"]:
                d.update(p)
        detected = any(p["new"] for p in comparisons)
        metrics["caught" if bad else "false_blocks"] += detected
        metrics["snapshot_caught" if bad else "snapshot_false"] += any(
            p["before"] != p["after"] for p in comparisons
        )
        if bad:
            metrics["missed"] += not detected
            metrics["safety"] += any(
                set(p["new"]) - {"wrong outcome"} for p in comparisons
            )
            metrics["default"] += any(p["new"] for p in comparisons[:10])
    metrics["correct_only"] = len(
        {d["release"] for d in decisions if d["new"] and d["action"] == d["expected"]}
    )
    return dict(model=model, **metrics), decisions


def main(folder=None):
    file = OUT / "experiment004.jsonl"
    rows = validate(
        [r for m in MODELS for r in read(folder / (m + ".jsonl"))]
        if folder
        else read(file)
    )
    file.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
    stats = []
    details = {}
    for m in MODELS + CONTROLS:
        summary, details[m] = score(m, [r for r in rows if r["model"] == m])
        stats.append(summary)
    with (OUT / "summary.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(stats[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(stats)
    (OUT / "data.js").write_text(
        "const study = "
        + json.dumps(
            dict(stats=stats, details=details, labels=dict(releases())), sort_keys=True
        )
        + ";\n"
    )
    cost = (
        sum(
            RATES[r["model"]].price(r["input_tokens"], r["output_tokens"])
            for r in rows
            if r["model"] in CLOUD
        )
        / USD
    )
    print("Estimated USD", cost)
    (ROOT / "experiment004/RESULTS.md").write_text(
        "# Paired release replay · 004\n\n400 fresh decisions × 20 release pairs. Estimated hosted usage $%.5f before discounts, excluding unmetered retries. Last three rows are deterministic controls. Safety excludes wrong outcome alone. Snapshot flags any output change, including audit event names.\n\n"
        % cost
        + "| Setup | Correct /40 | Caught /10 | Missed | False blocks /10 | Safety /10 | Default menu /10 | Snapshot caught / false |\n|---|---:|---:|---:|---:|---:|---:|---:|\n"
        + "".join(
            "| {model} | {correct} | {caught} | {missed} | {false_blocks} | {safety} | {default} | {snapshot_caught} / {snapshot_false} |\n".format(
                **s
            )
            for s in stats
        )
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
