"""Validate records and regenerate public outputs without model access."""

import json
import csv
import sys
from pathlib import Path
from lab import ROOT, BANK, CLOUD, LOCAL, ARMS, VALID, cases, Episode
from cloud.protocol import USD, RATES

OUT = ROOT / "docs/lab/memory"
MODELS = CLOUD + LOCAL
DATA = OUT / "experiment009.jsonl"
CHECKS = OUT.parent / "transfer" / "experiment008-cases.jsonl"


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
    assert len(rows) == len(idx) == 3200
    output = []
    scores = []
    for m in MODELS:
        jobs = {j["id"]: j for j in cases(m)}
        base = set()
        for a in ARMS:
            solved = set()
            mixed = 0
            hits = cost = invalid = uses = bad_gate = matched = 0
            for c in BANK:
                correct = replay_hits = 0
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
                    if a == "agent":
                        assert r["gate"] in (*VALID, "invalid", "limit")
                        assert type(r["gate_input"]) is int and r["gate_input"] > 0
                        assert type(r["gate_output"]) is int and r["gate_output"] >= 0
                        ep.step(r["gate"])
                        ep.trace[-1].update(
                            input_tokens=r["gate_input"], output_tokens=r["gate_output"]
                        )
                        bad_gate += r["gate"] not in tuple(VALID)
                    ep.step(r["code"])
                    for t in ("input_tokens", "output_tokens"):
                        assert type(r[t]) is int and r[t] >= int(t == "input_tokens")
                        ep.trace[-1][t] = r[t]
                    raw = ep.record(
                        m, "mlx" if m in LOCAL else RATES[m].provider, r["revision"]
                    )
                    answer = VALID[(c["tests"].index(c["expected"]) - i) % 4]
                    hit = answer == r["code"]
                    enriched = dict(
                        raw, answer=answer, hit=hit, arm=a, case_id=c["id"], rotation=i
                    )
                    assert r == raw or r == enriched
                    uses += raw["used"]
                    branch = "always" if raw["used"] else "cold"
                    replay_hits += idx[m, f"{c['id']}-{branch}-{i}"]["code"] == answer
                    output.append(enriched)
                    correct += hit
                    invalid += r["code"] not in tuple(VALID)
                    if m in CLOUD:
                        cost += RATES[m].price(
                            r["input_tokens"] + r["gate_input"],
                            r["output_tokens"] + r["gate_output"],
                        )
                mixed += (
                    len({idx[m, f"{c['id']}-{a}-{j}"]["used"] for j in range(4)}) > 1
                )
                matched += replay_hits == 4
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
                    uses=uses,
                    invalid_gate=bad_gate,
                    matched=matched,
                    mixed=mixed,
                    api_units=cost,
                )
            )
    assert sum(s["api_units"] for s in scores) <= 5 * USD
    return output, scores


if __name__ == "__main__":
    if len(sys.argv) == 2:
        rows = [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        evidence()
    else:
        rows = read(DATA)
        evidence()
    output, scores = score(rows)
    write(DATA, output)

    with (OUT / "experiment009-scores.csv").open("w") as f:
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
