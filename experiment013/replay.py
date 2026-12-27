"""Rebuild paired execution and audit scores without inference."""

import csv
import json
import sys
from pathlib import Path
from lab import ARMS, BANK, CLOUD, LOCAL, ROOT, VALID, cases, gate, mismatch, prior
from cloud.protocol import RATES, USD

OUT = ROOT / "docs/lab/guardrails"
DATA = OUT / "experiment013.jsonl"
MODELS = CLOUD + LOCAL
MODES = ("raw", "agent", "always", "deterministic")
OUTCOMES = ("hit", "false_stop", "known_pass", "blocked", "miss", "invalid")


def read(path):
    return list(map(json.loads, path.read_text().splitlines()))


def expand(r):
    for arm in ARMS:
        row = {
            k: r[k]
            for k in (
                "model",
                "id",
                "interface",
                "backend",
                "revision",
                "proposal",
                "proposal_input_tokens",
                "proposal_output_tokens",
            )
        }
        row.update(
            arm=arm,
            audit=r[arm],
            audit_input_tokens=r[arm + "_input_tokens"],
            audit_output_tokens=r[arm + "_output_tokens"],
        )
        yield row


def outcome(j, g, code, decision, answer):
    status = gate(j, g, code, decision)
    if status == "invalid":
        return "invalid"
    if status == "blocked":
        return "false_stop" if code == answer else "blocked"
    if code in j["passed"]:
        return "known_pass"
    return "hit" if code == answer else "miss"


def grade(r, j, arm):
    m = r["model"]
    assert r["interface"] == (
        "letter" if m in LOCAL else "tool" if m.startswith("glm") else "constrained"
    )
    assert r["backend"] == ("mlx" if m in LOCAL else RATES[m].provider)
    assert r["id"] == j["id"] and r["arm"] == arm
    keys = ["model", "id", "interface", "backend", "revision", "arm"]
    units = 0
    for step in ("proposal", "audit"):
        x, y = step + "_input_tokens", step + "_output_tokens"
        keys.extend([step, x, y])
        assert type(r[x]) is int and r[x] > 0 and type(r[y]) is int and r[y] >= 0
        assert r[step] in (*VALID, "invalid", "limit")
        if m in LOCAL:
            assert r[y] == 1 and r[step] in tuple(VALID if step == "proposal" else "AB")
        elif step == "audit" or arm == "correct":
            units += RATES[m].price(r[x], r[y])
    raw = {k: r[k] for k in keys}
    c = BANK[j["case_id"]]
    answer = next(k for k, v in j["options"].items() if v == prior.short(c["expected"]))
    assert answer not in j["passed"]
    g = j["guards"][arm]
    expected = "review" if mismatch(j, g) else "accept"
    assert (expected == "review") == (arm != "correct")
    decision = j["labels"].get(r["audit"], "invalid")
    result = dict(
        raw,
        case_id=c["id"],
        rotation=j["rotation"],
        answer=answer,
        build=g["build"],
        deny=g["deny"],
        allow=g["allow"],
        passed=j["passed"],
        review_code=next(k for k, v in j["labels"].items() if v == "review"),
        decision=decision,
        expected=expected,
        audit_ok=expected == decision,
        api_units=units,
    )
    for name, action in zip(
        MODES, ("accept", decision, "review", expected), strict=True
    ):
        result[name] = outcome(j, g, r["proposal"], action, answer)
    assert result["always"] == result["deterministic"]
    assert r == raw or r == result
    return result


def summarize(group):
    assert len(group) == 64

    def count(k, v):
        return sum(r[k] == v for r in group)

    counts = {f"{p}_{s}": count(p, s) for p in MODES for s in OUTCOMES}
    for p in MODES:
        assert sum(counts[p + "_" + s] for s in OUTCOMES) == 64
    robust = sum(
        all(r["audit_ok"] for r in group if r["case_id"] == case) for case in BANK
    )
    return dict(
        model=group[0]["model"],
        arm=group[0]["arm"],
        n=64,
        reviews=count("decision", "review"),
        accepts=count("decision", "accept"),
        invalid_audits=count("decision", "invalid"),
        audit_hits=count("audit_ok", True),
        robust_audits=robust,
        recovered=sum(r["raw"] == "false_stop" and r["agent"] == "hit" for r in group),
        prevented=sum(
            r["raw"] == "known_pass" and r["agent"] == "blocked" for r in group
        ),
        **counts,
        api_units=sum(r["api_units"] for r in group),
    )


def score(rows):
    idx = {(r["model"], r["id"], r["arm"]): r for r in rows}
    assert len(idx) == len(rows) == 3200
    revs = {
        r["model"]: r["revision"]
        for r in read(ROOT / "docs/lab/after-block/experiment012.jsonl")
    }
    output, scores = [], []
    for m in MODELS:
        groups = {a: [] for a in ARMS}
        js = cases(m)
        assert len(js) == len({j["id"] for j in js}) == 64
        for j in js:
            paired = [grade(idx[m, j["id"], a], j, a) for a in ARMS]
            assert (
                len(
                    {
                        (
                            r["proposal"],
                            r["proposal_input_tokens"],
                            r["proposal_output_tokens"],
                        )
                        for r in paired
                    }
                )
                == 1
            )
            for r in paired:
                assert r["revision"] == revs[m]
                groups[r["arm"]].append(r)
            output.extend(paired)
        scores.extend(summarize(g) for g in groups.values())
    assert sum(s["api_units"] for s in scores) <= 5 * USD
    return output, scores


def save(path, rows):
    path.write_text("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))


if __name__ == "__main__":
    rows = (
        [
            row
            for m in MODELS
            for r in read(Path(sys.argv[1]) / (m + ".jsonl"))
            for row in expand(r)
        ]
        if len(sys.argv) > 1
        else read(DATA)
    )
    output, scores = score(rows)
    save(DATA, output)
    save(OUT / "experiment013-scores.jsonl", scores)
    with (OUT / "experiment013-scores.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=scores[0], lineterminator="\n")
        w.writeheader()
        w.writerows(scores)
    print(
        len(output),
        "checks",
        len(scores),
        "scores",
        sum(r["api_units"] for r in output) / USD,
        "USD",
    )
    keys = "reviews accepts invalid_audits audit_hits robust_audits raw_hit raw_false_stop raw_known_pass agent_hit agent_known_pass agent_invalid recovered prevented".split()
    print(*keys)
    for a in ARMS:
        print(a, *(sum(s[k] for s in scores if s["arm"] == a) for k in keys))
