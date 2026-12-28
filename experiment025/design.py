"""Reverse each original menu before rotating. No old predictions in the runner."""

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
    SIZES,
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

OUT = ROOT / "docs/lab/duels"
POLICIES = ("random", "hard", "stable", "split", "easy")
PRIMARY = ("gpt-6-luna", "glm-5.3-flash")


def jobs(model):
    for c in original(model):
        a = ARMS.index(c["arm"])
        old = c["tests"]
        correct = old[LETTERS.index(c["answer"])]
        rev = (old[-a:] + old[:-a])[::-1]
        new = rev[a:] + rev[:a]
        assert new != old
        yield dict(
            c, id="D25-" + c["id"], tests=new, answer=LETTERS[new.index(correct)]
        )
