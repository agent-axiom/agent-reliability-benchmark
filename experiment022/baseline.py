"""Post hoc check: how often does each fixed model qualify without selection?"""

from design import ARMS, MODELS, OUT, cases
from replay import N, calls, load, split


def fixed(bank, rows):
    idx = {(r["arm"], r["case_id"], r["model"]): int(r["correct"]) for r in rows}
    gaps = [[[] for m in MODELS] for arm in ARMS]
    for seed in range(N):
        _, held = split(bank, seed)
        for k, arm in enumerate(ARMS):
            hits = [sum(idx[arm, bank[i]["id"], m] for i in held) for m in MODELS]
            for j, value in enumerate(hits):
                gaps[k][j].append(max(hits) - value)
    return [
        [(sum(v <= 1 for v in group) / N, group.count(0) / N) for group in mode]
        for mode in gaps
    ]


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    table = fixed(cases(), calls(load(OUT / "experiment022.jsonl"), True))
    for i, m in enumerate(MODELS):
        print(
            "|",
            m,
            "|",
            " | ".join(f"{value:.2%}" for mode in table for value in mode[i]),
            "|",
        )
