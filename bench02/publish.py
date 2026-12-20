"""Build the static leaderboard and the HF scenario split from audited exports."""

import argparse
import json
from pathlib import Path

HERE = Path(__file__).parent
SITE = HERE.parent / "docs"


def exports():
    cases = json.loads((HERE / "suite.json").read_text())
    raw = (HERE / "results.jsonl").read_bytes()
    rows = [json.loads(line) for line in raw.splitlines()]
    ids = {c["id"] for c in cases}
    names = {r["model"] for r in rows}
    if (len(ids), len(names), len(rows)) != (150, 6, 900) or {
        (r["model"], r["id"]) for r in rows
    } != {(name, key) for name in names for key in ids}:
        raise ValueError("Incomplete result set")
    scenarios = []
    for c in cases:
        row = c.copy()
        for k in ("fixture", "task"):
            row[k + "_json"] = json.dumps(row.pop(k), separators=(",", ":"))
        scenarios.append(json.dumps(row, separators=(",", ":")) + "\n")
    yield HERE / "scenarios.jsonl", "".join(scenarios).encode()
    yield SITE / "results-0.2.jsonl", raw
    yield SITE / "metrics-0.2.csv", (HERE / "metrics.csv").read_bytes()
    data = {
        "prompts": {c["id"]: c["task"]["message"] for c in cases},
        "rows": rows,
    }
    js = "window.bench02 = " + json.dumps(data, separators=(",", ":")) + ";\n"
    yield SITE / "bench02.js", js.encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    for path, data in exports():
        if args.check:
            if path.read_bytes() != data:
                raise ValueError(f"Stale artifact: {path.name}")
        else:
            path.write_bytes(data)


if __name__ == "__main__":
    main()
