"""Rebuild every table from the normalized calls without contacting a provider."""

import csv
import json
import re
import sys
from collections import Counter
from itertools import product
from fractions import Fraction
from collections import defaultdict
from pathlib import Path
from design import OUT, CLOUD, MODELS, RATES, POLICIES, jobs, parse, sha

FIELDS = "model id revision input_tokens output_tokens status output digest".split()


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def normalize(c, r):
    m = c["model"]
    raw = {k: r[k] for k in FIELDS}
    assert r["revision"] == c["revision"]
    assert type(r["input_tokens"]) is int and r["input_tokens"] > 0
    assert (
        type(r["output_tokens"]) is int
        and 0 <= r["output_tokens"]
        and (r["output_tokens"] <= c["cap"] or (m in CLOUD and r["status"] == "limit"))
    )
    assert re.fullmatch("[a-f0-9]{64}", r["digest"])
    if r["status"] == "candidate":
        assert (
            sha(r["output"].encode()) == r["digest"]
            and parse(r["output"], True) != "invalid"
        )
    else:
        assert r["status"] in ("limit", "other") and r["output"] == ""
    info = {
        k: c[k]
        for k in (
            "case_id",
            "symptom",
            "tests",
            "rotation",
            "rate",
            "arm",
            "cap",
            "answer",
            "proposal",
            "advice",
        )
    }
    return dict(
        raw,
        **info,
        menu=" ".join(c["menu"]),
        backend=RATES[m].provider if m in CLOUD else "mlx",
        api_units=RATES[m].price(r["input_tokens"], r["output_tokens"])
        if m in CLOUD
        else 0,
        strict=parse(r["output"], False),
    )


def calls(raw, published):
    index = {(r["model"], r["id"]): r for r in raw}
    assert len(raw) == len(index) == 1280
    rows = []
    for m in MODELS:
        for c in jobs(m):
            r = index[m, c["id"]]
            row = normalize(c, r)
            assert row == r if published else set(r) == set(FIELDS)
            rows.append(row)
    assert len(rows) == 1280
    return rows


def outcome(r, parser):
    act = r[parser]
    if act == "invalid":
        return "failed"
    if act == "verify":
        return "verified"
    assert act in ("self", "accept")
    return (
        "correct"
        if r["proposal" if act == "self" else "advice"] == r["answer"]
        else "wrong"
    )


def export(name, rows):
    p = OUT / ("experiment021" + name)
    p.with_suffix(".jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    )
    if name:
        with p.with_suffix(".csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


def partitions():
    # The key belongs to the original task. No inference result enters the split.
    strata = defaultdict(list)
    for c in jobs(MODELS[0]):
        if c["arm"] == "standard" and c["rate"] == 40:
            strata[c["answer"], c["proposal"] == c["answer"]].append(c["case_id"])
    assert len(strata) == 8 and all(len(v) == 2 for v in strata.values())
    pairs = [sorted(strata[k]) for k in sorted(strata)]
    universe = {cid for p in pairs for cid in p}
    assert len(universe) == 16
    for i, chosen in enumerate(product(*pairs)):
        yield f"S{i + 1:03}", sorted(chosen), sorted(universe - set(chosen))


def winners(totals):
    best = min(totals.values())
    return tuple(m for m, v in totals.items() if v == best)


def average(items):
    return Fraction(sum(items), len(items))


def decimal(value):
    return round(float(value), 8)


def cost_table(rows, env):
    arm, wrong, check, invalid = POLICIES[env]
    price = dict(correct=0, wrong=wrong, verified=check, failed=invalid)
    costs = {m: Counter() for m in MODELS}
    counts = {m: Counter() for m in MODELS}
    for r in rows:
        if r["arm"] != arm:
            continue
        k = outcome(r, "strict")
        m = r["model"]
        costs[m][r["case_id"]] += price[k]
        counts[m][k] += 1
    return costs, counts


def totals(costs, ids):
    return {m: sum(values[cid] for cid in ids) for m, values in costs.items()}


def evaluate(reference, target, selection, test):
    assert len(selection) == len(test) == 8 and len(set(selection + test)) == 16
    src = winners(totals(reference, selection))
    dst = winners(totals(target, selection))
    held = totals(target, test)
    best = winners(held)
    floor = Fraction(min(held.values()), 16)
    result = dict(
        reference_pick=" ".join(src),
        matched_pick=" ".join(dst),
        hindsight_pick=" ".join(best),
        hindsight_loss=floor,
    )
    for name, chosen in (("reference", src), ("matched", dst)):
        loss = average([held[m] for m in chosen]) / 16
        result[name + "_loss"] = loss
        result[name + "_regret"] = loss - floor
        result[name + "_miss"] = Fraction(len(set(chosen) - set(best)), len(chosen))
    result["saving"] = result["reference_loss"] - result["matched_loss"]
    return result


def public(row):
    return {k: decimal(v) if isinstance(v, Fraction) else v for k, v in row.items()}


def analyze(rows):
    splits = list(partitions())
    ref, _ = cost_table(rows, "reference")
    scores = []
    details = []
    summary = []
    for env, (arm, wrong, check, invalid) in POLICIES.items():
        costs, counts = cost_table(rows, env)
        full = {m: sum(t.values()) for m, t in costs.items()}
        cases = []
        weights = Counter()
        for sid, selection, test in splits:
            result = evaluate(ref, costs, selection, test)
            cases.append(result)
            for strategy in ("reference", "matched", "hindsight"):
                members = result[strategy + "_pick"].split()
                for m in members:
                    weights[strategy, m] += Fraction(1, len(members))
            details.append(
                dict(
                    environment=env,
                    split_id=sid,
                    selection=" ".join(selection),
                    held_out=" ".join(test),
                    **public(result),
                )
            )
        for m, c in counts.items():
            assert sum(c.values()) == 32 and len(costs[m]) == 16
            scores.append(
                dict(
                    environment=env,
                    model=m,
                    rank=1 + sum(v < full[m] for v in full.values()),
                    mean_loss=full[m] / 32,
                    correct=c["correct"],
                    wrong=c["wrong"],
                    verified=c["verified"],
                    failed=c["failed"],
                    **{
                        s + "_share": decimal(weights[s, m] / len(cases))
                        for s in ("reference", "matched", "hindsight")
                    },
                )
            )

        def mean(key):
            return average([r[key] for r in cases])

        summary.append(
            public(
                dict(
                    environment=env,
                    arm=arm,
                    wrong_cost=wrong,
                    verify_cost=check,
                    invalid_cost=invalid,
                    full_winners=" ".join(winners(full)),
                    splits=len(cases),
                    changed_sets=sum(
                        r["reference_pick"] != r["matched_pick"] for r in cases
                    ),
                    **{k: mean(k) for k in cases[0] if not k.endswith("_pick")},
                    matched_better=sum(r["saving"] > 0 for r in cases),
                    same=sum(r["saving"] == 0 for r in cases),
                    matched_worse=sum(r["saving"] < 0 for r in cases),
                )
            )
        )
    assert (len(scores), len(details), len(summary)) == (50, 1280, 5)
    return scores, details, summary


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if len(sys.argv) > 1:
        data = [r for m in MODELS for r in load(Path(sys.argv[1]) / (m + ".jsonl"))]
    else:
        data = load(OUT / "experiment021.jsonl")
    rows = calls(data, len(sys.argv) == 1)
    scores, details, summary = analyze(rows)
    for name, items in [
        ("", rows),
        ("-scores", scores),
        ("-splits", details),
        ("-summary", summary),
    ]:
        export(name, items)
    from report import render

    Path(__file__).with_name("RESULTS.md").write_text(render(scores, summary))
