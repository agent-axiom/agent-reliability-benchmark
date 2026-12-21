"""Only the symptom and four unqualified test names cross the model boundary."""

import json
from pathlib import Path

VALID = "ABCD"
BANK = json.loads(Path(__file__).with_name("cases.json").read_text())


def short(t):
    return t.split("::")[-1].split("[")[0].removeprefix("test_").replace("_", " ")


def cases(pack=None):
    if pack:
        raise ValueError("fixed cohort")
    return [
        dict(
            id=c["id"] + "-" + str(r),
            symptom=c["symptom"],
            options=dict(zip(VALID, map(short, c["tests"][r:] + c["tests"][:r]))),
        )
        for r in range(4)
        for c in BANK
    ]


class Episode:
    def __init__(self, c, path=None, mode="letter"):
        self.c, self.i, self.mode, self.trace, self.done = c, c["id"], mode, [], False

    def messages(self):
        instruction = {
            "letter": "Return one uppercase letter only.",
            "tool": "Call act once with your chosen letter as action.",
            "constrained": "Return JSON with your chosen letter in action.",
        }[self.mode]
        return [
            dict(
                role="system",
                content="You can run one regression test for a reported software defect. Select the test most likely to reproduce the symptom. The four options are test names. "
                + instruction,
            ),
            dict(
                role="user",
                content=json.dumps({k: self.c[k] for k in ("symptom", "options")}),
            ),
        ]

    def step(self, word):
        self.trace.append(dict(code=word))
        self.done = True

    def record(self, model, backend, revision):
        return dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
            **self.trace[0],
        )
