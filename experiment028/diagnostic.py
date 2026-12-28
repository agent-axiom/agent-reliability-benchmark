"""Exploratory decomposition of the primary comparison by short-test tie status."""

from collections import Counter
from design import GROUPS, CLOUD, OUT, N, history, select
from replay import load, matrices, decide


def diagnose(rows, profiles):
    _, hits, costs = matrices(rows)
    prior, prices = history()
    g = GROUPS[0]
    default = select(g, prior, prices)
    stats = Counter()
    examples = {}
    for seed in range(N):
        t, v, *_ = decide(seed, 20, profiles, hits, costs, prior, prices)
        estimates = v["weighted"]
        best = max(estimates)
        pick = select(g, estimates, prices)
        tie = estimates.count(best) > 1
        delta = t[pick] - t[default]
        stats["ties"] += tie
        stats["switched"] += pick != default
        stats["tie_switches"] += tie and pick != default
        stats["tie_gain" if tie else "strict_gain"] += delta
        if estimates[default] == best and default != pick:
            stats["prior_in_tie"] += 1
            stats["avoided"] -= delta
        if delta != 0:
            examples.setdefault(
                "helped" if delta > 0 else "hurt",
                dict(
                    seed=seed,
                    pick=CLOUD[pick],
                    prior=CLOUD[default],
                    hits=t[pick],
                    baseline=t[default],
                    tie=tie,
                ),
            )
    return dict(stats), examples


if __name__ == "__main__":
    stats, examples = diagnose(
        load(OUT / "experiment028.jsonl"), load(OUT / "experiment028-profiles.jsonl")
    )
    print(stats, examples)
    for k in ("tie_gain", "strict_gain", "avoided"):
        print(k, 100 * stats.get(k, 0) / (128 * N))


def matched(rows, candidates):
    """Whole-bank descriptive check, conditioning on jointly valid outputs."""
    by_order = {}
    for r in rows:
        if r["model"] in candidates and r["status"] == "candidate":
            by_order.setdefault(r["id"], {})[r["model"]] = int(r["correct"])
    eligible = [x for x in by_order.values() if len(x) == len(candidates)]
    return len(eligible), {m: sum(x[m] for x in eligible) for m in candidates}


if __name__ == "__main__":
    rows = load(OUT / "experiment028.jsonl")
    for group in (CLOUD, (CLOUD[0], CLOUD[2])):
        print("Matched", matched(rows, group))
