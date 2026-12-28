"""Exploratory breakdown of the primary pair's recommendations by winner."""

from collections import Counter
from design import CLOUD, N, PRIMARY, OUT, partition, suite, decisions
from replay import load, matrix, calls, profiles


def explain(rows):
    prof = list(profiles(rows))
    _, masks = matrix(rows)
    first, second = [masks[CLOUD.index(m)] for m in PRIMARY]

    def hits(answers, ids):
        mask = sum(1 << i for i in ids)
        return [(v & mask).bit_count() for v in answers]

    results = Counter()
    counts = Counter()
    for seed in range(N):
        pools, held = partition(seed)
        short = suite(pools, prof, "hard")[:20]
        left, right = hits(first, short), hits(second, short)
        a, b = sum(hits(first, held)), sum(hits(second, held))
        ref = (a > b) - (a < b)
        pick = decisions([x - y for x, y in zip(left, right, strict=True)], 1)["three"]
        results[pick, ref] += 1
        counts.update(
            short_left=sum(left), short_right=sum(right), held_left=a, held_right=b
        )
    print("Three vs reference | Flash | GLM | Tie")
    for k, label in [(1, "Flash"), (-1, "GLM"), (0, "Abstain")]:
        print(label, *(results[k, v] for v in (1, -1, 0)), sep=" | ")
    print(
        {
            k: round(v / N / (80 if k.startswith("short") else 128), 6)
            for k, v in counts.items()
        }
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    explain(calls(load(OUT / "experiment026.jsonl"), True))
