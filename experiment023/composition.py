"""Post hoc description of tie breaking in the pilot rankings, without new answers."""

from collections import Counter
from design import POLICIES, N, partition, bank, order


def profile(items, count=N):
    totals = Counter()
    for seed in range(count):
        pools, _ = partition(seed)
        for policy in POLICIES:
            for group in pools:
                ranked = order(group, items, policy)
                metric = {
                    "hard": "errors",
                    "easy": "errors",
                    "split": "cloud_disagreements",
                    "local": "local_errors",
                }.get(policy)
                if metric:
                    value = items[ranked[4]][metric]
                    totals[policy, "boundary"] += value == items[ranked[5]][metric]
                for i in ranked[:5]:
                    totals[policy, "errors"] += items[i]["errors"]
                    totals[policy, "discordant"] += items[i]["cloud_disagreements"] > 0
    return [
        dict(
            policy=p,
            boundary=totals[p, "boundary"] / (4 * count) if p != "random" else None,
            errors=totals[p, "errors"] / (20 * count),
            discordant=totals[p, "discordant"] / count,
        )
        for p in POLICIES
    ]


if __name__ == "__main__":
    for r in profile(bank()):
        print(
            "|",
            r["policy"],
            "|",
            f"{r['errors']:.2f}",
            "|",
            f"{r['discordant']:.2f}",
            "|",
            f"{r['boundary']:.2%}" if r["boundary"] is not None else "—",
            "|",
        )
