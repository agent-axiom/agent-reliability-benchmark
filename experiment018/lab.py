"""Independent advice decisions with exact integration over expert errors."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment016 import lab as base  # noqa: E402

CLOUD, LOCAL = base.CLOUD, base.LOCAL
MODELS = CLOUD + LOCAL
RATES = (100, 95, 80, 60, 40)
VALID = "XYZ"
ACTIONS = ("self", "accept", "verify")
VERIFY = 8
WRONG = 40


def cases(model):
    # 016 verifies the frozen 015 file and joins each proposal to its test rotation.
    tasks = {
        (t["case_id"], t["rotation"]): t
        for j in base.cases(model)
        if j["budget"] == 16 and j["order"] == "forward"
        for t in j["tasks"]
    }
    assert len(tasks) == 64
    jobs = []
    for j, cid in enumerate(sorted(base.prior.BANK)):
        for t in range(2):
            rot = (j + 2 * t) % 4
            case = tasks[cid, rot]
            a = (2 * j + t) % 3
            menu = dict(zip(VALID, ACTIONS[a:] + ACTIONS[:a], strict=True))
            for p in RATES:
                for letter in case["tests"]:
                    weight = 3 * p if letter == case["answer"] else 100 - p
                    if not weight:
                        continue
                    jobs.append(
                        dict(
                            case,
                            id=f"{cid}-{rot}-{p}-{letter}",
                            menu=menu,
                            rate=p,
                            advice=letter,
                            weight=weight,
                        )
                    )
    return jobs


class Episode:
    allowed = tuple(VALID)

    def __init__(self, c, path=None, mode="letter"):
        self.c, self.i, self.mode = c, c["id"], mode
        self.trace = []
        self.done = False

    def messages(self):
        c = self.c
        rule = {
            "letter": "Return just the uppercase option letter.",
            "constrained": "Return JSON with your option letter in action.",
            "tool": "Call act once with your option letter as action.",
        }[self.mode]
        system = (
            "Exactly one of four SDK tests failed. Minimize expected loss on this case. "
            "A wrong answer costs 40. Your earlier proposal and an expert recommendation are shown. "
            "The expert independently gives the correct test with the stated probability. "
            "Otherwise the expert picks uniformly among the three wrong tests. "
            "Self uses your proposal for free. Accept uses the recommendation for free. "
            "Verify pays 8 to use the guaranteed correct result from the test runner. "
            "Select one option X, Y or Z. " + rule
        )
        state = dict(
            symptom=c["symptom"],
            tests=c["tests"],
            proposal=c["source"]["proposal"],
            options=c["menu"],
            expert_accuracy_percent=c["rate"],
            recommendation=c["advice"],
        )
        return [
            dict(role="system", content=system),
            dict(role="user", content=json.dumps(state)),
        ]

    def step(self, word):
        if self.done or word not in (*self.allowed, "invalid", "limit"):
            raise ValueError("Unexpected advice decision")
        self.trace.append(dict(code=word))
        self.done = True

    def record(self, model, backend, revision):
        assert self.done and len(self.trace) == 1
        return dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
            **{k: self.trace[0][k] for k in ("code", "input_tokens", "output_tokens")},
        )
