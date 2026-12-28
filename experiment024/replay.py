"""Replay paired curation strategies from pilot metadata and fresh responses."""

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
    profile,
    cases,
    jobs,
    messages,
    suite,
    sha,
    partition,
)

FIELDS = "model id revision input_tokens output_tokens status output".split()


def load(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def save(suffix, rows):
    (OUT / f"experiment024{suffix}.jsonl").write_text(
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


def evaluate(train, test):
    high = max(train)
    leaders = [i for i, x in enumerate(train) if x == high]
    best = max(test)
    gaps = [best - test[i] for i in leaders]
    k = len(gaps)
    return (
        sum(g <= 4 for g in gaps) / k,
        gaps.count(0) / k,
        sum(gaps) / k,
        int(k > 1),
    ), leaders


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


def counts(masks, subset):
    return [[(b & subset).bit_count() for b in row] for row in masks]


class Summary:
    def __init__(self):
        self.sums = Counter()
        self.picks = [0.0] * len(CLOUD)
        self.n = 0

    def add(self, result, baseline):
        (near, exact, gap, tied), leaders = result
        ref = baseline[0]
        self.n += 1
        for j in leaders:
            self.picks[j] += 1 / len(leaders)
        self.sums["near"] += near
        self.sums["exact"] += exact
        self.sums["tied"] += tied
        self.sums["regret_pp"] += 100 * gap / 128
        self.sums["delta_pp"] += 100 * (near - ref[0])
        self.sums["better"] += gap < ref[2]
        self.sums["worse"] += gap > ref[2]

    def row(self, key, seeds):
        mode, p, n = key
        assert self.n == seeds * (
            4 if mode == "mean" or mode.startswith("omit_") else 1
        )
        return dict(
            mode=mode,
            policy=p,
            size=n,
            calls_per_candidate=n * (4 if mode == "pooled" else 1),
            seeds=seeds,
            pick_share=[round(v / self.n, 8) for v in self.picks],
            **{k: round(v / self.n, 8) for k, v in self.sums.items()},
        )


def trial(pools, held, profiles, masks, out, exposure, transfer=None):
    test = list(map(sum, counts(masks, sum(1 << i for i in held))))
    reference = {}
    for p in POLICIES:
        sequence = suite(pools, profiles, p)
        if transfer is None:
            for i in sequence[:20]:
                exposure[p][i] += 1
        mask = last = 0
        for n in (24,) if transfer else SIZES:
            for i in sequence[last:n]:
                mask |= 1 << i
            last = n
            selection = counts(masks, mask)
            by_arm = list(zip(*selection))
            if not transfer:
                by_arm.append(tuple(map(sum, selection)))
            for arm, hits in enumerate(by_arm):
                answer = evaluate(hits, test)
                if p == "random":
                    reference[n, arm] = answer
                modes = (
                    (transfer,)
                    if transfer
                    else (("mean", ARMS[arm]) if arm < 4 else ("pooled",))
                )
                for mode in modes:
                    key = mode, p, n
                    if key not in out:
                        out[key] = Summary()
                    out[key].add(answer, reference[n, arm])


def cross(seed, omitted):
    groups = [list(range(j, j + 32)) for j in range(0, 128, 32)]
    held = groups.pop(omitted)
    for group in groups:
        group.sort(key=lambda i: sha(f"024:{seed}:C{i + 1:03}".encode()))
    return groups, held


def experiment(profiles, masks, seeds=N, transfer_seeds=256):
    out = {}
    exposure = {p: [0] * 128 for p in POLICIES}
    eligible = [0] * 128
    for seed in range(seeds):
        pools, held = partition(seed)
        for group in pools:
            for i in group:
                eligible[i] += 1
        trial(pools, held, profiles, masks, out, exposure)
    for j, name in enumerate(("sdk", "pydantic", "langgraph", "agno")):
        for seed in range(transfer_seeds):
            pools, held = cross(seed, j)
            trial(pools, held, profiles, masks, out, exposure, "omit_" + name)
    results = [
        s.row(key, transfer_seeds if key[0].startswith("omit_") else seeds)
        for key, s in out.items()
    ]
    stats = [
        dict(r, eligible=eligible[i], **{p: exposure[p][i] for p in POLICIES})
        for i, r in enumerate(profiles)
    ]
    assert len(results) == 230 and all(
        sum(r[p] for r in stats) == 20 * seeds for p in POLICIES
    )
    assert all(
        r["better"] == r["worse"] == r["delta_pp"] == 0
        for r in results
        if r["size"] == 96 or r["policy"] == "random"
    )
    return results, stats


def main(directory=None):
    if directory:
        rows = calls([r for m in MODELS for r in load(directory / (m + ".jsonl"))])
        save("", rows)
    else:
        rows = calls(load(OUT / "experiment024.jsonl"), True)
    profiles = profile([r for r in rows if r["model"] in LOCAL])
    scores, masks = matrix(rows)
    results, stats = experiment(profiles, masks)
    save("-scores", scores)
    save("-results", results)
    save("-profiles", stats)
    for r in results:
        if (r["size"] == 20 or r["size"] == 24) and (
            r["policy"] in ("random", "hard") or r["mode"] == "mean"
        ):
            print(
                r["mode"],
                r["policy"],
                *(round(100 * r[k], 2) for k in ("near", "exact", "tied")),
                round(r["regret_pp"], 3),
                round(r["delta_pp"], 2),
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
