"""Rebuild every table from the normalized calls without contacting a provider."""

import csv
import json
import re
import sys
from collections import Counter
from itertools import combinations, product
from pathlib import Path
from design import OUT, CLOUD, MODELS, RATES, ARMS, jobs, parse, sha

FIELDS = "model id revision input_tokens output_tokens status output digest".split()
PARSERS = ("strict", "compatible")
BASE = ("plain256", "strict", 8)
GRID = list(product(ARMS[:-1], PARSERS, (8, 40))) + [("repeat", "strict", 8)]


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
        compatible=parse(r["output"], True),
    )


def calls(raw, published):
    index = {(r["model"], r["id"]): r for r in raw}
    assert len(raw) == len(index) == 1600
    rows = []
    for m in MODELS:
        for c in jobs(m):
            r = index[m, c["id"]]
            row = normalize(c, r)
            assert row == r if published else set(r) == set(FIELDS)
            rows.append(row)
    assert len(rows) == 1600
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


def board(rows, config):
    arm, parser, penalty = config
    scores = []
    for m in MODELS:
        block = [r for r in rows if r["arm"] == arm and r["model"] == m]
        n = len(block)
        counts = Counter(outcome(r, parser) for r in block)
        total = (
            counts["wrong"] * 40 + counts["verified"] * 8 + counts["failed"] * penalty
        )
        scores.append(
            dict(
                model=m,
                arm=arm,
                parser=parser,
                penalty=penalty,
                n=n,
                correct=counts["correct"],
                wrong=counts["wrong"],
                verified=counts["verified"],
                failed=counts["failed"],
                limited=sum(r["status"] == "limit" for r in block),
                total=total,
                mean_loss=round(total / n, 6),
            )
        )
    for r in scores:
        r["rank"] = 1 + sum(s["total"] < r["total"] for s in scores)
    return scores


def compare(a, b):
    before = {r["model"]: r["total"] for r in a}
    after = {r["model"]: r["total"] for r in b}
    assert before.keys() == after.keys()
    counts = Counter()
    for i, j in combinations(before, 2):
        x = before[i] - before[j]
        y = after[i] - after[j]
        if x * y < 0:
            kind = "reversed"
        elif x * y > 0:
            kind = "same"
        elif x == y == 0:
            kind = "tied_both"
        else:
            kind = "new_tie" if not y else "split_tie"
        counts[kind] += 1
    return {
        k: counts[k] for k in ("reversed", "same", "tied_both", "new_tie", "split_tie")
    }


def analyze(rows):
    tables = {key: board(rows, key) for key in GRID}
    scores = [r for table in tables.values() for r in table]
    comparisons = []
    for arm, parser, cost in GRID:
        other = tables[arm, parser, cost]
        comparisons.append(
            dict(
                arm=arm,
                parser=parser,
                penalty=cost,
                omit="none",
                **compare(tables[BASE], other),
            )
        )
    for cid in sorted({r["case_id"] for r in rows}):
        subset = [r for r in rows if r["case_id"] != cid]
        comparisons.append(
            dict(
                arm=BASE[0],
                parser=BASE[1],
                penalty=40,
                omit=cid,
                **compare(board(subset, BASE), board(subset, (*BASE[:2], 40))),
            )
        )
    assert len(scores) == 170 and len(comparisons) == 33
    return scores, comparisons


def export(name, rows):
    p = OUT / ("experiment020" + name)
    p.with_suffix(".jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    )
    if name:
        with p.with_suffix(".csv").open("w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    if len(sys.argv) > 1:
        data = [r for m in MODELS for r in load(Path(sys.argv[1]) / (m + ".jsonl"))]
    else:
        data = load(OUT / "experiment020.jsonl")
    rows = calls(data, len(sys.argv) == 1)
    scores, comparisons = analyze(rows)
    export("", rows)
    export("-scores", scores)
    export("-comparisons", comparisons)
    from report import render

    Path(__file__).with_name("RESULTS.md").write_text(render(rows, scores, comparisons))
