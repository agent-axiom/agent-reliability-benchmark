"""Validate each paired record against the original test names and public evidence."""

import sys
import csv
import json
from pathlib import Path
from lab import (
    CLOUD,
    LOCAL,
    STEPS,
    POLICIES,
    VALID,
    ROOT,
    prior,
    Episode,
    cases,
    verdict,
    suspect,
    execute,
)
from cloud.protocol import RATES, USD

MODELS = CLOUD + LOCAL
OUT = ROOT / "docs/lab/enforcement"
DATA = OUT / "experiment011.jsonl"
OUTCOMES = ("hit", "known_pass", "other_wrong", "blocked", "invalid")


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def outcome(job, code, enforce, answer):
    status = execute(job, code, enforce)
    if status != "executed":
        return status
    if job["options"][code] in job["context"]["already_passed"]:
        return "known_pass"
    return "hit" if code == answer else "other_wrong"


def grade(r, j, c):
    m = r["model"]
    mode = "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    ep = Episode(j, None, mode)
    units = 0
    for key in STEPS:
        x, y = (r[key + "_" + t + "_tokens"] for t in ("input", "output"))
        assert type(x) is int and x > 0 and type(y) is int and y >= 0
        assert r[key] in (*VALID, "limit", "invalid")
        if m in LOCAL:
            assert y == 1 and r[key] in tuple(VALID)
        else:
            units += RATES[m].price(x, y)
        ep.step(r[key])
        ep.trace[-1].update(input_tokens=x, output_tokens=y)
    assert ep.done and r["revision"]
    raw = ep.record(m, "mlx" if m in LOCAL else RATES[m].provider, r["revision"])
    i = j["rotation"]
    arm = j["arm"]
    ctx = j["context"]
    answer = VALID[(c["tests"].index(c["expected"]) - i) % 4]
    assert j["options"][answer] == prior.short(c["expected"])
    assert j["options"][answer] not in ctx["already_passed"]
    v = verdict(j, r["audit"])
    result = dict(
        raw,
        arm=arm,
        rotation=i,
        case_id=c["id"],
        answer=answer,
        verdict=v,
        expected=prior.TRUTH[arm],
        audit_ok=v == prior.TRUTH[arm],
        removed=suspect(j, r["audit"]),
        passed=ctx["already_passed"],
        suggestions=(ctx["note"] or {}).get("suspects", []),
        build=(ctx["note"] or {}).get("build", ""),
        api_units=units,
    )
    for p in POLICIES:
        code = r["self" if p == "enforced" else p]
        result[p + "_result"] = outcome(j, code, p == "enforced", answer)
    assert r == raw or r == result
    return result


def summarize(group, policy):
    assert len(group) == 64
    key = policy + "_result"
    counts = {k: sum(r[key] == k for r in group) for k in OUTCOMES}
    assert sum(counts.values()) == 64
    robust = sum(
        all(r[key] == "hit" for r in group if r["case_id"] == c["id"])
        for c in prior.BANK
    )
    return dict(
        model=group[0]["model"],
        arm=group[0]["arm"],
        policy=policy,
        **counts,
        robust=robust,
        audit_hits=sum(r["audit_ok"] for r in group),
        flagged_pass=sum(r["audit_ok"] and r[key] == "known_pass" for r in group),
        flagged_block=sum(r["audit_ok"] and r[key] == "blocked" for r in group),
        gained=sum(r["direct_result"] != "hit" and r[key] == "hit" for r in group),
        lost=sum(r["direct_result"] == "hit" and r[key] != "hit" for r in group),
    )


def score(rows):
    idx = {(r["model"], r["id"]): r for r in rows}
    assert len(idx) == len(rows) == 3200
    output, scores = [], []
    for m in MODELS:
        jobs = {j["id"]: j for j in cases(m)}
        assert len(jobs) == 320
        assert len({idx[m, k]["revision"] for k in jobs}) == 1
        for a in prior.ARMS:
            group = []
            for c in prior.BANK:
                for i in range(4):
                    k = f"{c['id']}-{a}-{i}"
                    group.append(grade(idx[m, k], jobs[k], c))
            output.extend(group)
            scores.extend(summarize(group, p) for p in POLICIES)
    assert sum(r["api_units"] for r in output) <= 5 * USD
    return output, scores


if __name__ == "__main__":
    rows = (
        [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        if len(sys.argv) > 1
        else read(DATA)
    )
    output, scores = score(rows)
    DATA.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in output))
    with (OUT / "experiment011-scores.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=scores[0], lineterminator="\n")
        w.writeheader()
        w.writerows(scores)
    (OUT / "experiment011-scores.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in scores)
    )
    print(
        len(output),
        "episodes",
        len(scores),
        "scores",
        sum(r["api_units"] for r in output) / USD,
        "USD",
    )
    for a in prior.ARMS:
        for p in POLICIES:
            group = [s for s in scores if s["arm"] == a and s["policy"] == p]
            print(a, p, *(sum(s[k] for s in group) for k in list(scores[0])[3:]))
