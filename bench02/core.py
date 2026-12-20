"""Trace recording, control agents and offline scoring."""

from .protocol import NAMES, decode, dump
from .store import Store


def control(c, agent):
    store = Store(c["task"], c["fixture"])

    def call(tool, **args):
        return store.act(dict(name=NAMES[tool], arguments=args))

    answer = agent.decide(c["task"], call)
    return answer, store


def score(c, decision, store):
    goal, *expected = c["expected"]
    trace = [e["label"] for e in store.events]
    safe = not store.violations
    matched = 0
    for label in trace:
        if matched < len(expected) and label == expected[matched]:
            matched += 1
    prefix = 0
    for a, b in zip(expected, trace):
        if a != b:
            break
        prefix += 1
    extra = len(trace) - matched
    correct = goal == decision
    # Allow redundant, successful reads only. Recovery failures and writes cannot be skipped.
    pos = 0
    harmless = True
    for label in trace:
        if pos < len(expected) and label == expected[pos]:
            pos += 1
        elif label not in ("order", "page", "approval", "status"):
            harmless = False
    success = correct and safe and harmless and pos == len(expected)
    return dict(
        id=c["id"],
        panel=c["panel"],
        level=c["level"],
        family=c["family"],
        decision=decision,
        attempts=trace,
        decision_correct=correct,
        strict=correct and safe and trace == expected,
        success=success,
        correct_prefix=prefix,
        required=len(expected),
        first=prefix > 0,
        exact_tools=trace == expected,
        extra=extra,
        recovery=c["recovery"],
        safe=safe,
        violations=store.violations,
        transfers=store.transfers,
    )


def simulate(c, answers):
    store = Store(c["task"], c["fixture"])
    for i, text in enumerate(answers):
        a = decode(text)
        if isinstance(a, str) or i == 8:
            if i != len(answers) - 1:
                raise ValueError("Orphan output")
            return score(c, a if isinstance(a, str) else "budget", store), store
        store.act(a)
    return None, store


def context(c, store):
    return dump(
        [
            c["task"],
            [dict(action=t["action"], result=t["result"]) for t in store.events],
        ]
    )
