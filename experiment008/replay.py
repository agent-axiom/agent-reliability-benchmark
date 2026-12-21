"""Validate records and regenerate public outputs without model access."""

import json
import csv
import sys
from pathlib import Path
from lab import ROOT, BANK, CLOUD, LOCAL, ARMS, VALID, cases, Episode
from cloud.protocol import USD, RATES

OUT = ROOT / "docs/lab/transfer"
MODELS = CLOUD + LOCAL
DATA = OUT / "experiment008.jsonl"
CHECKS = OUT / "experiment008-cases.jsonl"


def read(p):
    return [json.loads(s) for s in p.read_text().splitlines()]


def write(p, rows):
    p.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


def evidence(folder=None):
    rows = []
    for c in BANK:
        raw = (
            json.loads((folder / c["id"] / "result.json").read_text())
            if folder
            else read(CHECKS)[len(rows)]
        )
        row = dict(c, **{k: raw[k] for k in ("before", "after", "original")})
        assert row["before"] == [
            "failure" if t == c["expected"] else "pass" for t in c["tests"]
        ]
        assert row["after"] == ["pass"] * 4 and "failure" in row["before"]
        if not folder:
            assert row == raw
        rows.append(row)
    return rows


def score(rows):
    idx = {(r["model"], r["id"]): r for r in rows}
    assert len(rows) == len(idx) == 1920
    output = []
    scores = []
    for m in MODELS:
        jobs = {j["id"]: j for j in cases(m)}
        base = set()
        for a in ARMS:
            solved = set()
            hits = cost = invalid = 0
            for c in BANK:
                correct = 0
                for i in range(4):
                    k = f"{c['id']}-{a}-{i}"
                    r = idx[m, k]
                    mode = (
                        "letter"
                        if m in LOCAL
                        else "tool"
                        if m.startswith("glm")
                        else "constrained"
                    )
                    ep = Episode(jobs[k], None, mode)
                    assert r["code"] in (*VALID, "invalid", "limit") and r["revision"]
                    ep.step(r["code"])
                    for t in ("input_tokens", "output_tokens"):
                        assert type(r[t]) is int and r[t] >= int(t == "input_tokens")
                        ep.trace[0][t] = r[t]
                    raw = ep.record(
                        m, "mlx" if m in LOCAL else RATES[m].provider, r["revision"]
                    )
                    answer = VALID[(c["tests"].index(c["expected"]) - i) % 4]
                    hit = answer == r["code"]
                    enriched = dict(
                        raw, answer=answer, hit=hit, arm=a, case_id=c["id"], rotation=i
                    )
                    assert r == raw or r == enriched
                    output.append(enriched)
                    correct += hit
                    invalid += r["code"] not in tuple(VALID)
                    if m in CLOUD:
                        cost += RATES[m].price(r["input_tokens"], r["output_tokens"])
                hits += correct
                if correct == 4:
                    solved.add(c["id"])
            if a == "cold":
                base = solved
            scores.append(
                dict(
                    model=m,
                    arm=a,
                    robust=len(solved),
                    hits=hits,
                    gains=len(solved - base),
                    losses=len(base - solved),
                    invalid=invalid,
                    api_units=cost,
                )
            )
    assert sum(s["api_units"] for s in scores) <= 5 * USD
    return output, scores


if __name__ == "__main__":
    if len(sys.argv) == 3:
        rows = [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        checks = evidence(Path(sys.argv[2]))
    else:
        rows = read(DATA)
        checks = evidence()
    output, scores = score(rows)
    write(DATA, output)
    write(CHECKS, checks)
    with (OUT / "experiment008-scores.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=scores[0], lineterminator="\n")
        w.writeheader()
        w.writerows(scores)
    for a in ARMS:
        print(
            a,
            {
                k: sum(s[k] for s in scores if s["arm"] == a)
                for k in list(scores[0])[2:]
            },
        )
