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
    PRIOR,
    RULES,
    decisions,
    reorder,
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
    (OUT / f"experiment026{suffix}.jsonl").write_text(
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


class Tally:
    def __init__(self):
        self.tied = self.on_ties = self.wins = self.errors = self.skips = 0
        self.withheld_good = self.withheld_bad = 0

    def add(self, ref, pick, base):
        if ref == 0:
            self.tied += 1
            self.on_ties += pick != 0
        elif not pick:
            self.skips += 1
            self.withheld_good += base * ref > 0
            self.withheld_bad += base * ref < 0
        elif pick * ref > 0:
            self.wins += 1
        else:
            self.errors += 1

    def row(self, key, baseline):
        a, b, mode, n, p, rule = key
        decided = self.wins + self.errors
        d = decided + self.skips
        risk = ratio(self.errors, decided)
        base = ratio(baseline.errors, baseline.errors + baseline.wins)
        delta = (
            round(100 * (risk - base), 7)
            if base is not None and risk is not None
            else None
        )
        if rule in ("three", "all", "gap4", "gap8"):
            assert self.wins + self.withheld_good == baseline.wins
            assert self.errors + self.withheld_bad == baseline.errors
        return dict(
            left=CLOUD[a],
            right=CLOUD[b],
            mode=mode,
            size=n,
            policy=p,
            rule=rule,
            calls_per_model=n * ({"first": 1, "prior": 0}.get(rule, 4)),
            splits=d + self.tied,
            held_ties=self.tied,
            picks_on_ties=self.on_ties,
            decisive=d,
            correct=self.wins,
            wrong=self.errors,
            deferred=self.skips,
            coverage=ratio(decided, d),
            risk=risk,
            risk_delta_pp=delta,
            wrong_rate=ratio(self.errors, d),
            correct_withheld=self.withheld_good,
            wrong_withheld=self.withheld_bad,
            loss=ratio(5 * self.errors + self.skips, 5 * d),
            target=bool(
                decided
                and 2 * decided >= d
                and 20 * self.errors <= decided
                and delta is not None
                and delta < 0
            ),
        )


def compare(rows, masks, seeds=N):
    prof = list(profiles(rows))
    bank = cases()
    valid = {
        (r["model"], r["case_id"], r["arm"]) for r in rows if r["status"] == "candidate"
    }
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
    plans = []
    tallies = {}
    for i, j in pairs:
        prior = 1 if PRIOR.index(CLOUD[i]) < PRIOR.index(CLOUD[j]) else -1
        for mode in ("full", "valid"):
            bits = []
            for k in range(4):
                x, y = masks[i][k], masks[j][k]
                v = (legal[i][k] & legal[j][k]) if mode == "valid" else (1 << 128) - 1
                bits.append((x & ~y & v, y & ~x & v))
            groups = {}
            for n in SIZES if mode == "full" else (20,):
                for p in POLICIES:
                    group = {rule: Tally() for rule in RULES}
                    groups[n, p] = group
                    for rule, t in group.items():
                        tallies[i, j, mode, n, p, rule] = t
            plans.append((prior, bits, groups))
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
            for n in SIZES:
                selections[n, p] = sum(1 << k for k in seq[:n])
        for prior, bits, groups in plans:
            ref = sum((x & hold).bit_count() - (y & hold).bit_count() for x, y in bits)
            for key, group in groups.items():
                sel = selections[key]
                margins = [
                    (x & sel).bit_count() - (y & sel).bit_count() for x, y in bits
                ]
                picks = decisions(margins, prior)
                for rule, pick in picks.items():
                    group[rule].add(ref, pick, picks["pooled"])
    results = [t.row(key, tallies[(*key[:-1], "pooled")]) for key, t in tallies.items()]
    assert len(results) == 504 and all(r["splits"] == seeds for r in results)
    return results, prof


def main(folder=None):
    rows = (
        calls([r for m in MODELS for r in load(folder / (m + ".jsonl"))])
        if folder
        else calls(load(OUT / "experiment026.jsonl"), True)
    )
    scores, masks = matrix(rows)
    results, prof = compare(rows, masks)
    save("", rows)
    save("-scores", scores)
    save("-cases", [dict(c, choices=reorder(c["choices"])) for c in cases()])
    save("-profiles", prof)
    save("-results", results)
    for r in results:
        if (
            r["size"] == 20
            and r["mode"] == "full"
            and r["policy"] == "hard"
            and r["rule"] in ("three", "pooled")
        ):
            print(
                *[
                    r[k]
                    for k in (
                        "left",
                        "right",
                        "rule",
                        "coverage",
                        "risk",
                        "wrong",
                        "held_ties",
                        "target",
                    )
                ]
            )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else None)
