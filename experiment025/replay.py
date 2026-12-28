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
    cases,
    jobs,
    messages,
    suite,
    partition,
)

FIELDS = "model id revision input_tokens output_tokens status output".split()


def load(path):
    return [json.loads(s) for s in path.read_text().splitlines()]


def save(suffix, rows):
    (OUT / f"experiment025{suffix}.jsonl").write_text(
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


class Tally:
    def __init__(self):
        self.n = self.null = self.tied = self.left = self.right = self.win = (
            self.draw
        ) = self.flips = self.cells = 0

    def add(self, reference, margin, flips, usable, held):
        self.n += 1
        if not held or not usable:
            self.null += 1
        elif not reference:
            self.tied += 1
        else:
            self.left += reference > 0
            self.right += reference < 0
            self.win += reference * margin > 0
            self.draw += margin == 0
            self.flips += flips
            self.cells += usable

    def row(self, key):
        a, b, mode, n, p = key
        d = self.left + self.right
        assert self.n == d + self.tied + self.null

        def frac(x, y=d):
            return round(x / y, 9) if y else None

        return dict(
            left=CLOUD[a],
            right=CLOUD[b],
            mode=mode,
            size=n,
            policy=p,
            calls_per_model=n * (4 if mode == "pooled" else 1),
            trials=self.n,
            missing=self.null,
            held_ties=self.tied,
            decisive=d,
            fixed_left=frac(self.left),
            fixed_right=frac(self.right),
            correct=frac(self.win),
            tie=frac(self.draw),
            reversed=frac(d - self.win - self.draw),
            accuracy=frac(self.win + self.draw / 2),
            conditional=frac(self.win, d - self.draw),
            signal=frac(self.flips, self.cells),
            usable=frac(self.cells),
        )


def compare(rows, masks, seeds=N):
    prof = list(profiles(rows))
    valid = {
        (r["model"], r["case_id"], r["arm"]) for r in rows if r["status"] == "candidate"
    }
    bank = cases()
    legal = [
        [
            sum(1 << i for i, c in enumerate(bank) if (m, c["id"], a) in valid)
            for a in ARMS
        ]
        for m in CLOUD
    ]
    pairs = sorted(
        combinations(range(4), 2),
        key=lambda pair: tuple(CLOUD[i] for i in pair) != PRIMARY,
    )
    assert tuple(CLOUD[i] for i in pairs[0]) == PRIMARY
    out = {}

    def counter(i, j, mode, n, p):
        key = i, j, mode, n, p
        if key not in out:
            out[key] = Tally()
        return out[key]

    plans = {}
    for i, j in pairs:
        for clean in (False, True):
            both = (
                [x & y for x, y in zip(legal[i], legal[j])]
                if clean
                else [(1 << 128) - 1] * 4
            )
            bits = [
                (a & ~b & v, b & ~a & v, v) for a, b, v in zip(masks[i], masks[j], both)
            ]
            plans[i, j, clean] = bits
    for seed in range(seeds):
        pools, held = partition(seed)
        hold = sum(1 << k for k in held)
        for group in pools:
            for k in group:
                prof[k]["eligible"] += 1
        selections = {}
        for p in POLICIES:
            seq = suite(pools, prof, p)
            for k in seq[:20]:
                prof[k][p] += 1
            mask = last = 0
            for n in SIZES:
                for k in seq[last:n]:
                    mask |= 1 << k
                selections[n, p] = mask
                last = n
        for (i, j, clean), bits in plans.items():
            ref = sum(
                (a & hold).bit_count() - (b & hold).bit_count() for a, b, v in bits
            )
            total = sum((v & hold).bit_count() for a, b, v in bits)
            band = (
                "margin1"
                if abs(ref) == 1
                else "margin2_4"
                if abs(ref) <= 4
                else "margin5"
            )
            for (n, p), sel in selections.items():
                if clean and n != 20:
                    continue
                combined = diff = 0
                avg = counter(i, j, "valid" if clean else "mean", n, p)
                for arm, (a, b, v) in zip(ARMS, bits):
                    x = (a & sel).bit_count()
                    y = (b & sel).bit_count()
                    stats = (ref, x - y, x + y, (sel & v).bit_count(), total)
                    avg.add(*stats)
                    if not clean:
                        counter(i, j, arm, n, p).add(*stats)
                        if ref and i == pairs[0][0] and j == pairs[0][1] and n == 20:
                            counter(i, j, band, n, p).add(*stats)
                        combined += x - y
                        diff += x + y
                if not clean:
                    counter(i, j, "pooled", n, p).add(ref, combined, diff, n * 4, total)
    for band in ("margin1", "margin2_4", "margin5"):
        for p in POLICIES:
            counter(*pairs[0], band, 20, p)
    result = []
    for key, t in out.items():
        r = t.row(key)
        base = out[(*key[:-1], "random")]
        d = t.left + t.right
        assert d == base.left + base.right
        r["delta_pp"] = (
            round(100 * (2 * (t.win - base.win) + t.draw - base.draw) / (2 * d), 8)
            if d
            else None
        )
        if r["size"] == 96:
            assert r["delta_pp"] in (0, None)
        result.append(r)
    assert len(result) == 1305
    return result, prof


def main(folder=None):
    rows = (
        calls([r for m in MODELS for r in load(folder / (m + ".jsonl"))])
        if folder
        else calls(load(OUT / "experiment025.jsonl"), True)
    )
    scores, masks = matrix(rows)
    results, prof = compare(rows, masks)
    save("", rows)
    save("-scores", scores)
    save("-cases", [dict(c, choices=c["choices"][::-1]) for c in cases()])
    save("-profiles", prof)
    save("-results", results)
    for r in results:
        if r["size"] == 20 and r["mode"] in ("mean", "valid") and r["policy"] == "hard":
            print(
                *[
                    r[k]
                    for k in (
                        "left",
                        "right",
                        "mode",
                        "accuracy",
                        "delta_pp",
                        "tie",
                        "fixed_left",
                        "held_ties",
                    )
                ]
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
