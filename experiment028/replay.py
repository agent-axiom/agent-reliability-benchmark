"""Replay selection against historical priors from pilot metadata and fresh responses."""

import json
from collections import Counter
from pathlib import Path
import sys
from design import (
    ARMS,
    CLOUD,
    LETTERS,
    LOCAL,
    PILOT,
    MODELS,
    N,
    OUT,
    POLICIES,
    RATES,
    SIZES,
    USD,
    GROUPS,
    history,
    select,
    estimates,
    sample,
    strata,
    cases,
    jobs,
    messages,
    partition,
)

FIELDS = "model id revision input_tokens output_tokens status output".split()


def load(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def save(suffix, rows):
    (OUT / f"experiment028{suffix}.jsonl").write_text(
        "".join(json.dumps(r, sort_keys=True) + "\n" for r in rows)
    )


def calls(rows, published=False):
    result = []
    keys = [c for m in MODELS for c in jobs(m)]
    for c, r in zip(keys, rows, strict=True):
        m = c["model"]
        assert all(r[k] == c[k] for k in ("id", "model", "revision"))
        x, y = r["input_tokens"], r["output_tokens"]
        assert type(x) is int and type(y) is int and x > 0 and y >= 0
        valid = r["status"] == "candidate"
        assert r["status"] in ("candidate", "other", "limit")
        assert r["output"] in tuple(LETTERS) if valid else r["output"] == ""
        if m not in CLOUD:
            assert valid and y == 1
        if y > c["cap"]:
            assert r["status"] == "limit"
        prediction = c["tests"][LETTERS.index(r["output"])] if valid else ""
        item = dict(
            {k: r[k] for k in FIELDS},
            case_id=c["case_id"],
            arm=c["arm"],
            prediction=prediction,
            correct=r["output"] == c["answer"],
            api_units=RATES[m].price(x, y) if m in CLOUD else 0,
            prompt=json.dumps(messages(c)),
        )
        assert r == (item if published else {k: r[k] for k in FIELDS})
        result.append(item)
    assert sum(r["api_units"] for r in result) <= 5 * USD
    return result


def matrix(rows):
    idx = {(r["model"], r["case_id"], r["arm"]): r for r in rows}
    items = cases()
    scores = []
    masks = []
    for m in MODELS:
        arms = ARMS if m in CLOUD else PILOT
        groups = [[idx[m, c["id"], a] for c in items] for a in arms]
        hits = [
            sum(1 << i for i, r in enumerate(group) if r["correct"]) for group in groups
        ]
        if m in CLOUD:
            masks.append(hits)
        scores.append(
            dict(
                model=m,
                role="candidate" if m in CLOUD else "pilot",
                calls=len(arms) * 128,
                hits=sum(bits.bit_count() for bits in hits),
                by_order=[bits.bit_count() for bits in hits],
                always_right=sum(
                    all(r["correct"] for r in records) for records in zip(*groups)
                ),
                changed=sum(
                    len({r["prediction"] for r in records}) > 1
                    for records in zip(*groups)
                ),
                invalid=sum(
                    r["status"] != "candidate" for group in groups for r in group
                ),
                api_units=sum(r["api_units"] for group in groups for r in group),
            )
        )
    return scores, masks


def profiles(rows):
    local = {
        (r["model"], r["case_id"], r["arm"]): r["correct"]
        for r in rows
        if r["model"] in LOCAL
    }
    assert len(local) == 1536
    for c in cases():
        key = c["id"]
        hits = [sum(local[m, key, a] for m in LOCAL) for a in PILOT]
        yield dict(
            case_id=key,
            errors=12 - sum(hits),
            disagreement=sum(k * (6 - k) for k in hits),
            double_misses=sum(not any(local[m, key, a] for a in PILOT) for m in LOCAL),
            eligible=0,
            **dict.fromkeys(POLICIES, 0),
        )


def ratio(a, b):
    return round(a / b, 10) if b else None


def matrices(rows):
    scores, masks = matrix(rows)
    hits = [
        [sum((mask >> i) & 1 for mask in orders) for i in range(128)]
        for orders in masks
    ]
    costs = [[0] * 128 for _ in CLOUD]
    for r in rows:
        if r["model"] in CLOUD:
            costs[CLOUD.index(r["model"])][int(r["case_id"][1:]) - 1] += r["api_units"]
    return scores, hits, costs


def decide(seed, n, prof, hits, costs, prior, prices):
    pools, held = partition(seed)
    groups = strata(seed, pools, prof)
    truth = tuple(sum(row[i] for i in held) for row in hits)
    draws = {p: list(sample(groups, n, p)) for p in ("random", "weighted")}
    raw = {
        p: tuple(sum(row[i] * w for i, w, _ in draw) for row in hits)
        for p, draw in draws.items()
    }
    weight = sum(w for _, w, _ in draws["weighted"])
    values = estimates(n, prior, raw["random"], raw["weighted"], weight)
    spend = {
        p: tuple(sum(row[i] for i, _, _ in draw) for row in costs)
        for p, draw in draws.items()
    }
    spend["blend"] = spend["weighted"]
    spend["prior"] = spend["cheap"] = (0,) * 4
    return truth, values, spend, draws, held


def compare(prof, hits, costs):
    prior, prices = history()
    table = {(n, g, p): Counter() for n in SIZES for g in GROUPS for p in POLICIES}
    baseline = {g: select(g, prior, prices) for g in GROUPS}
    for seed in range(N):
        for n in SIZES:
            truth, values, spend, draws, held = decide(
                seed, n, prof, hits, costs, prior, prices
            )
            if n == 20:
                reserved = set(held)
                for i, q in enumerate(prof):
                    q["eligible"] += i not in reserved
                for p, draw in draws.items():
                    for i, _, _ in draw:
                        prof[i][p] += 1
                        if p == "weighted":
                            prof[i]["blend"] += 1
            for g in GROUPS:
                best = max(truth[i] for i in g)
                default = baseline[g]
                for p in POLICIES:
                    cell = table[n, g, p]
                    pick = select(g, values[p], prices)
                    gain = truth[pick] - truth[default]
                    cell[pick] += 1
                    cell["win"] += truth[pick] == best
                    cell["gain"] += gain
                    cell["hits"] += truth[pick]
                    cell["loss"] += best - truth[pick]
                    cell["cost"] += sum(spend[p][i] for i in g)
                    if pick != default:
                        effect = (
                            "better" if gain > 0 else "worse" if gain < 0 else "flat"
                        )
                        cell[effect] += 1
                        cell.setdefault("first_" + effect, seed)
    for (n, g, p), cell in table.items():
        counts = [cell[i] for i in g]
        assert sum(counts) == N
        calls_per = 0 if p in ("cheap", "prior") else n * 4
        yield dict(
            size=n,
            candidates=[CLOUD[i] for i in g],
            policy=p,
            splits=N,
            picks=counts,
            prior_pick=CLOUD[baseline[g]],
            accuracy=ratio(cell["hits"], 128 * N),
            regret_pp=ratio(100 * cell["loss"], 128 * N),
            gain_pp=ratio(100 * cell["gain"], 128 * N),
            best_rate=ratio(cell["win"], N),
            better=cell["better"],
            worse=cell["worse"],
            flat=cell["flat"],
            first_better=cell.get("first_better"),
            first_worse=cell.get("first_worse"),
            hosted_calls=calls_per * len(g),
            cost_usd=ratio(cell["cost"], USD * N),
        )


def main(folder=None):
    rows = (
        calls([r for m in MODELS for r in load(folder / (m + ".jsonl"))])
        if folder
        else calls(load(OUT / "experiment028.jsonl"), True)
    )
    scores, hits, costs = matrices(rows)
    prof = list(profiles(rows))
    prior, prices = history()
    for i, s in enumerate(scores):
        s.update(
            prior_hits=prior[i] if i < 4 else None,
            prior_api_units=prices[i] if i < 4 else None,
        )
    results = list(compare(prof, hits, costs))
    assert len(results) == 140
    save("", rows)
    save("-scores", scores)
    save("-profiles", prof)
    save("-results", results)
    for r in results:
        if r["size"] == 20 and len(r["candidates"]) == 4:
            print(
                r["policy"],
                r["regret_pp"],
                r["gain_pp"],
                r["picks"],
                r["better"],
                r["worse"],
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
