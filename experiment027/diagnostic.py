"""Describe paired winner changes for the primary comparison after collection."""

from collections import Counter
from design import PRIMARY, N, OUT, partition, strata, sample
from replay import load, calls, counts, profiles, totals


def transitions(rows):
    prof = list(profiles(rows))
    diff, denom = next(
        (d, k) for key, d, k in counts(rows) if key == (*PRIMARY, "full")
    )
    table = Counter()
    examples = {}
    winners = Counter()
    for seed in range(N):
        pools, held = partition(seed)
        reference = sum(diff[i] for i in held)
        winners[(reference > 0) - (reference < 0)] += 1
        if not reference:
            continue
        groups = strata(seed, pools, prof)
        labels = []
        for plan in ("tilted", "weighted"):
            margin, _ = totals(diff, denom, sample(groups, 20, plan))
            labels.append(
                "tie" if not margin else "right" if reference * margin > 0 else "wrong"
            )
        key = tuple(labels)
        examples.setdefault(key, seed)
        table[key] += 1
    return table, examples, winners


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    t, seeds, wins = transitions(calls(load(OUT / "experiment027.jsonl"), True))
    print("Held-out wins (left, right, ties)", wins[1], wins[-1], wins[0])
    for (old, new), n in sorted(t.items()):
        print(old, new, n, "first example", seeds[old, new])
