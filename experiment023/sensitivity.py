"""Post hoc check for a ceiling effect. Keep the pilot and suites fixed."""

from design import MODELS, N, OUT, bank, partition, POLICIES
from replay import Summary, calls, evaluate, load, matrix, suites, totals


def excluding_sol(items, masks):
    keep = [i for i, m in enumerate(MODELS) if m != "gpt-6.2-sol"]
    assert len(keep) == 9
    scores = [masks[0][i] for i in keep]
    stats = {p: Summary() for p in POLICIES}
    for seed in range(N):
        pools, held = partition(seed)
        test = totals(scores, sum(1 << i for i in held))
        for policy in POLICIES:
            _, subset = next(suites(pools, items, policy, (20,)))
            answer = evaluate(totals(scores, subset), test)
            if policy == "random":
                reference = answer
            stats[policy].add(answer, reference)
    return [v.row(("primary", k, 20), N) for k, v in stats.items()]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    items = bank()
    _, masks = matrix(calls(load(OUT / "experiment023.jsonl"), True), items)
    for r in excluding_sol(items, masks):
        print(
            f"| {r['policy']} | {r['near']:.2%} | {r['near_delta_pp']:+.2f} | {r['exact']:.2%} | {r['regret_pp']:.3f} |"
        )
