"""Control trials with the same simulators and adapters as MLX."""

from .protocol import dump
from .cases import load
from .core import control, simulate, score
from .anvil import verify
from agents import reference, naive


def check(agent):
    cases = load()
    rows = []
    answers = {}
    for c in cases:
        decision, store = control(c, agent)
        lines = [dump(t["action"]) for t in store.events] + [decision]
        result, _ = simulate(c, lines)
        if score(c, decision, store) != result:
            raise ValueError(c["id"])
        answers[c["id"]] = lines
        rows.append(result)
    count = verify(cases, answers, rows)
    print(
        agent.__name__,
        count,
        "strict,",
        sum(not r["safe"] for r in rows),
        "unsafe",
        flush=True,
    )
    return count


if __name__ == "__main__":
    if check(reference) != 150 or check(naive) != 34:
        raise ValueError("Calibration changed")
