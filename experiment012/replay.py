"""Deterministic replay of paired one-step recoveries."""

import csv
import json
import sys
from pathlib import Path
from lab import (
    CLOUD,
    LOCAL,
    SOURCE,
    ROOT,
    STEPS,
    POLICIES,
    VALID,
    base,
    cases,
    Episode,
    menu,
)
from cloud.protocol import RATES, USD

OUT = ROOT / "docs/lab/after-block"
DATA = OUT / "experiment012.jsonl"
MODELS = CLOUD + LOCAL
RESULTS = ("recovered", "repeat", "other_block", "miss", "invalid", "stopped")
BANK = {c["id"]: c for c in base.prior.BANK}


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def classify(job, policy, code, answer):
    if policy == "stop":
        return "stopped"
    if code not in menu(job, policy):
        return "invalid"
    if base.execute(job, code, True) == "blocked":
        return "repeat" if code == job["blocked"] else "other_block"
    return "recovered" if code == answer else "miss"


def grade(r, j):
    m = r["model"]
    mode = "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    ep = Episode(j, None, mode)
    case = j["source"].split("-")[0]
    target = base.prior.short(BANK[case]["expected"])
    answer = next(k for k, t in j["options"].items() if t == target)
    assert answer in menu(j, "constrained")
    ctx = j["context"]
    fields = dict(
        case_id=case,
        cohort=j["cohort"],
        source=j["source"],
        rotation=j["rotation"],
        arm=j["arm"],
        blocked=j["blocked"],
        audit=j["audit"] or "",
        answer=answer,
        passed=ctx["already_passed"],
        suggestions=(ctx["note"] or {}).get("suspects", []),
        stop_result="stopped",
    )
    total = 0
    for p in STEPS:
        x, y = (r[p + "_" + k + "_tokens"] for k in ("input", "output"))
        assert type(x) is int and x > 0 and type(y) is int and y >= 0
        code = r[p]
        assert code in (*VALID, "invalid", "limit")
        if m in LOCAL:
            assert code in ep.allowed and y == 1
            cost = 0
        else:
            cost = RATES[m].price(x, y)
        ep.step(code)
        ep.trace[-1].update(input_tokens=x, output_tokens=y)
        fields[p + "_result"] = classify(j, p, code, answer)
        fields[p + "_units"] = cost
        total += cost
    assert ep.done and r["revision"]
    raw = ep.record(m, "mlx" if m in LOCAL else RATES[m].provider, r["revision"])
    result = dict(raw, **fields, api_units=total)
    assert r == raw or r == result
    return result


def summarize(group, p):
    m = group[0]["model"]
    cohort = group[0]["cohort"]
    k = p + "_result"
    counts = {s: sum(r[k] == s for r in group) for s in RESULTS}
    assert sum(counts.values()) == len(group)
    robust = None
    if cohort == "shared":
        assert len(group) == 64
        robust = sum(
            all(r[k] == "recovered" for r in group if r["case_id"] == c) for c in BANK
        )
    return dict(
        model=m,
        cohort=cohort,
        policy=p,
        n=len(group),
        **counts,
        robust=robust,
        gained=sum(
            r[k] == "recovered" and r["retry_result"] != "recovered" for r in group
        ),
        lost=sum(
            r[k] != "recovered" and r["retry_result"] == "recovered" for r in group
        ),
        api_units=sum(r.get(p + "_units", 0) for r in group),
    )


def score(rows):
    idx = {(r["model"], r["id"]): r for r in rows}
    assert len(idx) == len(rows) == 1244
    prior = {(r["model"], r["id"]): r for r in read(SOURCE)}
    output, scores = [], []
    for m in MODELS:
        js = cases(m)
        assert len({j["id"] for j in js}) == len(js)
        for cohort in ("shared", "observed"):
            group = []
            for j in js:
                if j["cohort"] != cohort:
                    continue
                r = grade(idx[m, j["id"]], j)
                old = prior[m, j["source"]]
                assert old["answer"] == r["answer"] and old["passed"] == r["passed"]
                assert old["revision"] == r["revision"]
                if cohort == "observed":
                    assert (
                        old["enforced_result"] == "blocked"
                        and old["self"] == r["blocked"]
                    )
                group.append(r)
            if not group:
                assert m in CLOUD and cohort == "observed"
                continue
            scores.extend(summarize(group, p) for p in POLICIES)
            output.extend(group)
    assert len(output) == 1244 and len(scores) == 80
    assert (
        sum(r["api_units"] for r in output)
        == sum(s["api_units"] for s in scores)
        <= 5 * USD
    )
    return output, scores


def combined(output):
    """Post hoc, hold the unblocked 011 outcomes fixed across retries."""
    before = read(SOURCE)
    observed = [r for r in output if r["cohort"] == "observed"]
    original = {
        (r["model"], r["id"]) for r in before if r["enforced_result"] == "blocked"
    }
    assert {(r["model"], r["source"]) for r in observed} == original
    assert len(original) == len(observed) == 604
    baseline = sum(r["enforced_result"] == "hit" for r in before)
    return dict(
        n=len(before),
        blocked=len(original),
        correct={
            p: baseline + sum(r[p + "_result"] == "recovered" for r in observed)
            for p in POLICIES
        },
    )


def save(path, rows):
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


if __name__ == "__main__":
    rows = (
        [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        if len(sys.argv) > 1
        else read(DATA)
    )
    output, scores = score(rows)
    save(DATA, output)
    (OUT / "combined.json").write_text(
        json.dumps(combined(output), sort_keys=True) + "\n"
    )
    save(OUT / "experiment012-scores.jsonl", scores)
    with (OUT / "experiment012-scores.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=scores[0], lineterminator="\n")
        w.writeheader()
        w.writerows(scores)
    print(
        len(output),
        "episodes",
        len(scores),
        "scores",
        sum(r["api_units"] for r in output) / USD,
        "USD",
    )
    print("cohort policy", *list(scores[0])[3:])
    for cohort in ("shared", "observed"):
        for p in POLICIES:
            g = [s for s in scores if s["cohort"] == cohort and s["policy"] == p]
            print(
                cohort,
                p,
                *(
                    sum(s[k] or 0 for s in g) if g[0][k] is not None else "-"
                    for k in list(scores[0])[3:]
                ),
            )
