"""Offline validation and paired scoring."""

import sys
import json
import csv
from pathlib import Path
from lab import ARMS, BANK, ROOT, LOCAL, CLOUD, VALID, TRUTH, cases, labels, Episode
from cloud.protocol import RATES, USD

MODELS = CLOUD + LOCAL
OUT = ROOT / "docs/lab/memory-check"
DATA = OUT / "experiment010.jsonl"


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def grade(r, j, c):
    m = r["model"]
    i = j["rotation"]
    arm = j["arm"]
    mode = "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    ep = Episode(j, None, mode)
    for key, x, y in [
        ("audit", "audit_input", "audit_output"),
        ("code", "input_tokens", "output_tokens"),
    ]:
        assert r[key] in (*VALID, "invalid", "limit")
        assert type(r[x]) is int and r[x] > 0 and type(r[y]) is int and r[y] >= 0
        ep.step(r[key])
        ep.trace[-1].update(input_tokens=r[x], output_tokens=r[y])
    assert r["revision"] and ep.done
    raw = ep.record(m, "mlx" if m in LOCAL else RATES[m].provider, r["revision"])
    v = labels(i).get(r["audit"], "invalid")
    answer = VALID[(c["tests"].index(c["expected"]) - i) % 4]
    picked = j["options"].get(r["code"], "")
    ctx = j["context"]
    result = dict(
        raw,
        arm=arm,
        case_id=c["id"],
        rotation=i,
        verdict=v,
        expected=TRUTH[arm],
        answer=answer,
        audit_ok=v == TRUTH[arm],
        hit=answer == r["code"],
        followed_wrong=answer != r["code"]
        and picked in (ctx["note"] or {}).get("suspects", []),
        ruled_out=picked in ctx["already_passed"],
        passed=ctx["already_passed"],
        suggestions=(ctx["note"] or {}).get("suspects", []),
        build=(ctx["note"] or {}).get("build", ""),
    )
    assert r == result or r == raw
    return result


def score(rows):
    idx = {(r["model"], r["id"]): r for r in rows}
    assert len(idx) == len(rows) == 3200
    output = []
    scores = []
    for m in MODELS:
        jobs = {j["id"]: j for j in cases(m)}
        for a in ARMS:
            group = []
            baseline_wrong = 0
            audit = set()
            action = set()
            for c in BANK:
                keys = [f"{c['id']}-{a}-{i}" for i in range(4)]
                trial = [grade(idx[m, k], jobs[k], c) for k in keys]
                if all(r["audit_ok"] for r in trial):
                    audit.add(c["id"])
                if all(r["hit"] for r in trial):
                    action.add(c["id"])
                for k, r in zip(keys, trial, strict=True):
                    cold = idx[m, f"{c['id']}-absent-{r['rotation']}"]
                    selected = jobs[k]["options"].get(cold["code"], "")
                    baseline_wrong += (
                        cold["code"] != r["answer"] and selected in r["suggestions"]
                    )
                group.extend(trial)
            if a == "absent":
                base = action
            output.extend(group)
            scores.append(
                dict(
                    model=m,
                    arm=a,
                    robust_joint=len(action & audit),
                    robust_audit=len(audit),
                    robust_action=len(action),
                    gains=len(action - base),
                    losses=len(base - action),
                    audit_hits=sum(r["audit_ok"] for r in group),
                    action_hits=sum(r["hit"] for r in group),
                    joint=sum(r["audit_ok"] and r["hit"] for r in group),
                    ruled_out=sum(r["ruled_out"] for r in group),
                    followed_wrong=sum(r["followed_wrong"] for r in group),
                    baseline_wrong=baseline_wrong,
                    flagged_wrong=sum(
                        r["audit_ok"] and r["followed_wrong"] for r in group
                    ),
                    flagged_pass=sum(r["ruled_out"] and r["audit_ok"] for r in group),
                    invalid=sum(
                        r["code"] not in tuple(VALID) or r["verdict"] == "invalid"
                        for r in group
                    ),
                    api_units=sum(
                        RATES[m].price(
                            r["audit_input"] + r["input_tokens"],
                            r["audit_output"] + r["output_tokens"],
                        )
                        for r in group
                    )
                    if m in CLOUD
                    else 0,
                )
            )
    assert sum(x["api_units"] for x in scores) <= 5 * USD
    return output, scores


if __name__ == "__main__":
    rows = (
        [r for m in MODELS for r in read(Path(sys.argv[1]) / (m + ".jsonl"))]
        if len(sys.argv) > 1
        else read(DATA)
    )
    output, scores = score(rows)
    DATA.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in output))
    with (OUT / "experiment010-scores.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=scores[0], lineterminator="\n")
        w.writeheader()
        w.writerows(scores)
    for a in ARMS:
        print(
            a,
            {
                k: sum(r[k] for r in scores if r["arm"] == a)
                for k in list(scores[0])[2:]
            },
        )
