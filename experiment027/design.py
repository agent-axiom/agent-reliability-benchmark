"""Swap the last two options before rotating. No old predictions in the runner."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment024.design import (  # noqa: E402,F401
    CLOUD,
    LOCAL,
    LETTERS,
    MODELS,
    PILOT,
    ARMS,
    N,
    REVISIONS,
    RATES,
    USD,
    URLS,
    messages,
    record,
    payload,
    cases,
    partition,
    sha,
    jobs as original,
)

OUT = ROOT / "docs/lab/bias"
POLICIES = ("hard", "random", "tilted", "weighted", "balanced")
PRIMARY = ("glm-5.3-flash", "glm-5.3")
# Per-project quotas, from hardest to easiest. Each stratum has eight items.
QUOTAS = {
    16: ((2, 1, 1), (2, 1, 1)),
    20: ((3, 1, 1), (2, 2, 1)),
    32: ((5, 2, 1), (3, 3, 2)),
    48: ((7, 3, 2), (4, 4, 4)),
}
SIZES = tuple(QUOTAS)


def reorder(menu):
    return [menu[i] for i in (0, 1, 3, 2)]


def jobs(model):
    for c in original(model):
        a = ARMS.index(c["arm"])
        old = c["tests"]
        correct = old[LETTERS.index(c["answer"])]
        rev = reorder(old[-a:] + old[:-a])
        new = rev[a:] + rev[:a]
        assert new != old
        yield dict(
            c, id="D27-" + c["id"], tests=new, answer=LETTERS[new.index(correct)]
        )


def strata(seed, pools, prof):
    def draw(i):
        return sha(f"027:{seed}:C{i + 1:03}".encode())

    out = []
    for group in pools:
        ranked = sorted(group, key=lambda i: -prof[i]["errors"])
        out.append(
            (group, ranked, [sorted(ranked[k : k + 8], key=draw) for k in (0, 8, 16)])
        )
    return out


def sample(groups, n, policy):
    """Return (question index, integer weight, difficulty tier) for each selection."""
    from math import lcm

    if policy not in POLICIES:
        raise ValueError(policy)
    quota = QUOTAS[n][int(policy == "balanced")]
    scale = lcm(*quota)
    for base, ranked, bins in groups:
        if policy in ("hard", "random"):
            for i in (ranked if policy == "hard" else base)[: n // 4]:
                yield i, 1, ranked.index(i) // 8
        else:
            for k, count in enumerate(quota):
                weight = 1 if policy == "tilted" else scale // count
                for i in bins[k][:count]:
                    yield i, weight, k
