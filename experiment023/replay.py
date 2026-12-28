"""Replay paired curation strategies from pilot metadata and fresh responses."""

import json
from collections import Counter
from pathlib import Path
import sys
from design import (
    ARMS,
    CLOUD,
    LETTERS,
    MODES,
    MODELS,
    N,
    OUT,
    POLICIES,
    RATES,
    SIZES,
    USD,
    bank,
    jobs,
    messages,
    order,
    partition,
)

FIELDS = "model id revision input_tokens output_tokens status output".split()


def load(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def save(suffix, rows):
    (OUT / f"experiment023{suffix}.jsonl").write_text(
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


def matrix(rows, items):
    idx = {(r["case_id"], r["model"], r["arm"]): r for r in rows}
    masks = []
    scores = []
    for m in MODELS:
        by_arm = [[idx[c["id"], m, a] for c in items] for a in ARMS]
        x, y = [
            sum(1 << i for i, r in enumerate(group) if r["correct"]) for group in by_arm
        ]
        masks.append((x, y))
        scores.append(
            dict(
                model=m,
                plus2=x.bit_count(),
                plus3=y.bit_count(),
                both=(x & y).bit_count(),
                changed=sum(
                    a["prediction"] != b["prediction"] for a, b in zip(*by_arm)
                ),
                invalid=sum(
                    r["status"] != "candidate" for group in by_arm for r in group
                ),
                api_units=sum(r["api_units"] for group in by_arm for r in group),
            )
        )
    return scores, list(zip(*masks))


def evaluate(train, test):
    high = max(train)
    leaders = [i for i, x in enumerate(train) if x == high]
    best = max(test)
    gaps = [best - test[i] for i in leaders]
    k = len(gaps)
    return (
        sum(g <= 1 for g in gaps) / k,
        gaps.count(0) / k,
        sum(gaps) / k,
        int(k > 1),
    ), leaders


def totals(bitsets, subset):
    return [(bits & subset).bit_count() for bits in bitsets]


def suites(pools, items, policy, sizes):
    groups = [order(pool, items, policy) for pool in pools]
    sequence = [i for combo in zip(*groups) for i in combo]
    mask = 0
    last = 0
    for n in sizes:
        for i in sequence[last:n]:
            mask |= 1 << i
        yield n, mask
        last = n


class Summary:
    def __init__(self):
        self.sums = Counter()
        self.shares = Counter()
        self.count = 0

    def add(self, answer, reference):
        row, winners = answer
        self.count += 1
        for k, v in zip(("near", "exact", "gap", "tied"), row, strict=True):
            self.sums[k] += v
        for i in winners:
            self.shares[i] += 1 / len(winners)
        # Compare split-level expected regret after uniform tie breaking.
        delta = row[2] - reference[0][2]
        self.sums["better"] += delta < 0
        self.sums["worse"] += delta > 0
        self.sums["near_delta_pp"] += 100 * (row[0] - reference[0][0])

    def row(self, key, count):
        mode, policy, n = key
        held = 16 if mode == "hundred" else 32
        assert self.count == count
        stats = {k: round(v / count, 8) for k, v in self.sums.items()}
        stats["regret_pp"] = round(100 * self.sums["gap"] / count / held, 8)
        del stats["gap"]
        return dict(
            mode=mode,
            policy=policy,
            size=n,
            holdout=held,
            splits=count,
            reference_size=100 if held == 16 else n,
            pick_share=[round(self.shares[i] / count, 8) for i in range(len(MODELS))],
            **stats,
        )


def experiment(items, masks, count=N):
    results = {}
    freq = {p: [0] * 128 for p in POLICIES}
    eligible = [0] * 128
    for seed in range(count):
        for held in (32, 16):
            pools, hold = partition(seed, held)
            tests = [totals(bits, sum(1 << i for i in hold)) for bits in masks]
            if held == 32:
                for group in pools:
                    for i in group:
                        eligible[i] += 1
            baseline = {}
            for policy in POLICIES:
                sizes = (
                    SIZES
                    if held == 32
                    else ((20, 100) if policy == "random" else (20,))
                )
                menus = list(suites(pools, items, policy, sizes))
                if held == 16 and policy == "random":
                    menus.reverse()
                for n, mask in menus:
                    if held == 32 and n == 20:
                        bits = mask
                        while bits:
                            low = bits & -bits
                            freq[policy][low.bit_length() - 1] += 1
                            bits -= low
                    train = [totals(bits, mask) for bits in masks]
                    if held == 16:
                        modes = {"hundred": (0, 0)}
                    else:
                        modes = dict(MODES)
                        if policy in ("random", "local"):
                            modes["cloud_only"] = (0, 0)
                    for mode, (a, b) in modes.items():
                        limit = len(CLOUD) if mode == "cloud_only" else len(MODELS)
                        outcome = evaluate(train[a][:limit], tests[b][:limit])
                        key = mode, policy, n
                        ref = (mode, 100 if held == 16 else n)
                        if policy == "random" and (held == 32 or n == 100):
                            baseline[ref] = outcome
                        if key not in results:
                            results[key] = Summary()
                        results[key].add(outcome, baseline[ref])
    rows = [v.row(k, count) for k, v in results.items()]
    exposure = [
        dict(case_id=c["id"], eligible=eligible[i], **{p: freq[p][i] for p in POLICIES})
        for i, c in enumerate(items)
    ]
    return rows, exposure


def main(directory=None):
    items = bank()
    assert load(OUT / "experiment023-cases.jsonl") == items
    if directory:
        rows = calls([r for m in MODELS for r in load(directory / (m + ".jsonl"))])
        save("", rows)
    else:
        rows = calls(load(OUT / "experiment023.jsonl"), True)
    scores, masks = matrix(rows, items)
    comparisons, freq = experiment(items, masks)
    assert len(comparisons) == 125
    for mode in MODES:
        full = [r for r in comparisons if r["mode"] == mode and r["size"] == 96]
        assert len(full) == 5 and all(
            r["better"] == r["worse"] == 0 and r["pick_share"] == full[0]["pick_share"]
            for r in full
        )
    assert all(sum(r[p] for r in freq) == N * 20 for p in POLICIES)
    save("-scores", scores)
    save("-results", comparisons)
    save("-frequency", freq)
    for r in comparisons:
        if (
            r["size"] == 20
            or r["mode"] == "hundred"
            or (r["size"] == 96 and r["policy"] == "random")
        ):
            print(
                r["mode"],
                r["size"],
                r["policy"],
                *(round(r[k] * 100, 2) for k in ("near", "exact", "tied")),
                round(r["regret_pp"], 3),
                round(r["near_delta_pp"], 2),
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
