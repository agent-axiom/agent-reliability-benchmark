"""Replay paired curation strategies from pilot metadata and fresh responses."""

import json
from itertools import combinations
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
    PRIMARY,
    sample,
    strata,
    reorder,
    cases,
    jobs,
    messages,
    partition,
)

FIELDS = "model id revision input_tokens output_tokens status output".split()


def load(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def save(suffix, rows):
    (OUT / f"experiment027{suffix}.jsonl").write_text(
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


def counts(rows):
    lookup = {
        (r["model"], r["case_id"], r["arm"]): r for r in rows if r["model"] in CLOUD
    }
    for i, j in combinations(range(4), 2):
        left, right = CLOUD[i], CLOUD[j]
        for mode in ("full", "valid"):
            diff = []
            denom = []
            for item in cases():
                pairs = [
                    (lookup[left, item["id"], a], lookup[right, item["id"], a])
                    for a in ARMS
                ]
                usable = [
                    (x, y)
                    for x, y in pairs
                    if mode == "full" or x["status"] == y["status"] == "candidate"
                ]
                diff.append(
                    sum(int(x["correct"]) - int(y["correct"]) for x, y in usable)
                )
                denom.append(len(usable))
            yield (left, right, mode), diff, denom


def totals(diff, denom, items):
    x = n = 0
    for i, w, _ in items:
        x += diff[i] * w
        n += denom[i] * w
    if n == 0:
        raise ValueError("No paired observations")
    return x, n


class Tally:
    def __init__(self):
        self.n = self.pool = self.est = self.mae = self.ssq = self.test_error = 0
        self.right = self.wrong = self.pass_count = self.held_ties = 0
        self.better = self.worse = 0

    def add(self, pick, pool, held, tilted):
        x, m = pick
        y, n = pool
        z, k = held
        u, v = tilted
        error = 100 * (x * n - y * m) / (m * n)
        self.n += 1
        self.est += 100 * x / m
        self.pool += 100 * y / n
        self.mae += abs(error)
        self.ssq += error**2
        self.test_error += 100 * abs(x * k - z * m) / (k * m)
        # Compare absolute errors with integer cross-products to preserve exact ties.
        d = abs(x * n - y * m) * v - abs(u * n - y * v) * m
        self.better += d < 0
        self.worse += d > 0
        if not z:
            self.held_ties += 1
        elif not x:
            self.pass_count += 1
        elif z * x > 0:
            self.right += 1
        else:
            self.wrong += 1

    def row(self, key):
        left, right, mode, size, policy = key
        picks = self.right + self.wrong
        d = picks + self.pass_count
        assert d + self.held_ties == self.n
        return dict(
            left=left,
            right=right,
            mode=mode,
            size=size,
            policy=policy,
            calls_per_model=4 * size,
            splits=self.n,
            estimate_pp=ratio(self.est, self.n),
            pool_pp=ratio(self.pool, self.n),
            bias_pp=ratio(self.est - self.pool, self.n),
            mae_pp=ratio(self.mae, self.n),
            rmse_pp=round((self.ssq / self.n) ** 0.5, 10),
            holdout_mae_pp=ratio(self.test_error, self.n),
            closer=self.better,
            farther=self.worse,
            held_ties=self.held_ties,
            decisive=d,
            correct=self.right,
            wrong=self.wrong,
            tied=self.pass_count,
            coverage=ratio(picks, d),
            risk=ratio(self.wrong, picks),
            accuracy=ratio(2 * self.right + self.pass_count, 2 * d),
        )


def compare(rows, seeds=N):
    prof = list(profiles(rows))
    plans = sorted(counts(rows), key=lambda t: t[0][:2] != PRIMARY)
    out = {}
    for seed in range(seeds):
        pools, held = partition(seed)
        groups = strata(seed, pools, prof)
        eligible = [(k, 1, 0) for g in pools for k in g]
        test = [(k, 1, 0) for k in held]
        for k, _, _ in eligible:
            prof[k]["eligible"] += 1
        suites = {(n, p): list(sample(groups, n, p)) for n in SIZES for p in POLICIES}
        for p in POLICIES:
            for k, _, _ in suites[20, p]:
                prof[k][p] += 1
        for key, diff, denom in plans:
            truth = totals(diff, denom, eligible)
            check = totals(diff, denom, test)
            for n in SIZES if key[2] == "full" else (20,):
                values = {p: totals(diff, denom, suites[n, p]) for p in POLICIES}
                for p, val in values.items():
                    idx = (*key, n, p)
                    if idx not in out:
                        out[idx] = Tally()
                    out[idx].add(val, truth, check, values["tilted"])
    result = [t.row(key) for key, t in out.items()]
    assert len(result) == 150 and all(r["splits"] == seeds for r in result)
    assert all(p["weighted"] == p["tilted"] for p in prof)
    return result, prof


def main(folder=None):
    rows = (
        calls([r for m in MODELS for r in load(folder / (m + ".jsonl"))])
        if folder
        else calls(load(OUT / "experiment027.jsonl"), True)
    )
    scores, _ = matrix(rows)
    results, prof = compare(rows)
    save("", rows)
    save("-scores", scores)
    save("-cases", [dict(c, choices=reorder(c["choices"])) for c in cases()])
    save("-profiles", prof)
    save("-results", results)
    for r in results:
        if r["size"] == 20 and (r["left"], r["right"]) == PRIMARY:
            print(
                *[
                    r[k]
                    for k in (
                        "mode",
                        "policy",
                        "bias_pp",
                        "mae_pp",
                        "accuracy",
                        "risk",
                        "coverage",
                    )
                ]
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
