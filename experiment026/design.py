"""Swap the middle two options before rotating. No old predictions in the runner."""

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
    suite,
    jobs as original,
)

OUT = ROOT / "docs/lab/abstain"
POLICIES = ("hard", "random")
PRIMARY = ("glm-5.3-flash", "glm-5.3")
SIZES = (8, 16, 20, 32, 48)
RULES = ("pooled", "three", "all", "gap4", "gap8", "first", "prior")
PRIOR = ("gpt-6.2-sol", "gpt-6-luna", "glm-5.3-flash", "glm-5.3")


def reorder(menu):
    return [menu[i] for i in (0, 2, 1, 3)]


def jobs(model):
    for c in original(model):
        a = ARMS.index(c["arm"])
        old = c["tests"]
        correct = old[LETTERS.index(c["answer"])]
        rev = reorder(old[-a:] + old[:-a])
        new = rev[a:] + rev[:a]
        assert new != old
        yield dict(
            c, id="D26-" + c["id"], tests=new, answer=LETTERS[new.index(correct)]
        )


def decisions(margins, prior):
    """Left wins are positive. Zero means no recommendation."""
    net = sum(margins)
    lead = int(net > 0) - int(net < 0)
    votes = sum(x * lead > 0 for x in margins)
    return dict(
        pooled=lead,
        three=lead if votes >= 3 else 0,
        all=lead if votes == 4 else 0,
        gap4=lead if abs(net) >= 4 else 0,
        gap8=lead if abs(net) >= 8 else 0,
        first=int(margins[0] > 0) - int(margins[0] < 0),
        prior=prior,
    )
