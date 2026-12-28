"""Secondary checks for selection value and local difficulty calibration."""

from design import CLOUD, LOCAL, N, OUT, POLICIES, partition, profile, suite
from replay import calls, load, matrix, counts, evaluate


def controls(rows):
    profiles = profile([r for r in rows if r["model"] in LOCAL])
    _, masks = matrix(rows)
    gaps = [[] for _ in CLOUD]
    difficulty = {p: [0, 0] for p in POLICIES}
    omitted = {m: {"hard": [], "random": []} for m in CLOUD}
    for seed in range(N):
        groups, held = partition(seed)
        scores = list(map(sum, counts(masks, sum(1 << i for i in held))))
        for i, hits in enumerate(scores):
            gaps[i].append(max(scores) - hits)
        for policy in POLICIES:
            tests = suite(groups, profiles, policy)[:20]
            difficulty[policy][0] += sum(profiles[i]["errors"] for i in tests)
            hit_counts = counts(masks, sum(1 << i for i in tests))
            if policy in ("random", "hard"):
                for j, m in enumerate(CLOUD):
                    test = scores[:j] + scores[j + 1 :]
                    for hits in zip(*(hit_counts[:j] + hit_counts[j + 1 :])):
                        omitted[m][policy].append(evaluate(hits, test)[0][0])
            difficulty[policy][1] += 320 - sum(map(sum, hit_counts))
    print("| Fixed choice | Near | Exact | Mean gap (pp) |")
    print("|---|---:|---:|---:|")
    for m, g in zip(CLOUD, gaps, strict=True):
        print(
            f"| {m} | {sum(i <= 4 for i in g) / N:.2%} | {g.count(0) / N:.2%} | {100 * sum(g) / 128 / N:.3f} |"
        )
    print()
    print("| Suite of 20 | Pilot error rate | Hosted error rate |")
    print("|---|---:|---:|")
    for p, (x, y) in difficulty.items():
        print(f"| {p} | {x / N / 240:.2%} | {y / N / 320:.2%} |")

    print()
    print("| Candidate removed | Random near | Hard near | Difference (pp) |")
    print("|---|---:|---:|---:|")
    for m, r in omitted.items():
        a, b = (sum(r[p]) / (4 * N) for p in ("random", "hard"))
        print(f"| {m} | {a:.2%} | {b:.2%} | {100 * (b - a):+.2f} |")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    controls(calls(load(OUT / "experiment024.jsonl"), True))
