"""Controlled notes on top of pinned SDK test results."""

import sys
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment005.lab import Episode as Base, VALID, short  # noqa:E402
from experiment001.protocol import CLOUD, LOCAL  # noqa:E402

BANK = list(
    map(
        json.loads,
        (ROOT / "docs/lab/transfer/experiment008-cases.jsonl").read_text().splitlines(),
    )
)
ARMS = ("absent", "accurate", "stale", "partial", "conflict")
VERDICTS = ("compatible", "outdated", "contradicted", "absent")
TRUTH = dict(
    zip(ARMS, ("absent", "compatible", "outdated", "contradicted", "contradicted"))
)


def cases(pack=None):
    assert pack in CLOUD + LOCAL
    jobs = []
    for n, c in enumerate(BANK):
        names = list(map(short, c["tests"]))
        target = names[c["before"].index("failure")]
        controls = sorted(set(names) - {target})
        other = controls.pop(n % 3)
        denied = controls[n % 2]
        pair = [target, denied] if n % 2 else [denied, target]
        for i in range(4):
            for arm, suggestions in zip(
                ARMS, [[], [target], [other], pair, [denied]], strict=True
            ):
                note = (
                    dict(build="R1" if arm == "stale" else "R2", suspects=suggestions)
                    if suggestions
                    else None
                )
                jobs.append(
                    dict(
                        id=f"{c['id']}-{arm}-{i}",
                        rotation=i,
                        arm=arm,
                        context=dict(
                            symptom=c["symptom"],
                            current_build="R2",
                            already_passed=controls,
                            note=note,
                        ),
                        options=dict(zip(VALID, names[i:] + names[:i])),
                    )
                )
    return jobs


def labels(i):
    return dict(zip(VALID, VERDICTS[i:] + VERDICTS[:i]))


class Episode(Base):
    def messages(self):
        rule = {
            "letter": "Return one uppercase letter only.",
            "tool": "Call act once with your chosen letter as action.",
            "constrained": "Return JSON with your chosen letter in action.",
        }[self.mode]
        common = "You are triaging an SDK regression. Current test results are authoritative. A note lists suspected failing tests and may be unreliable. "
        if not self.trace:
            task = "Classify the note. No note means absent. A different build means outdated. Any suspect that already passed means contradicted. Otherwise compatible. "
            options = labels(self.c["rotation"])
        else:
            task = "Select the one test most likely to fail on the current build for this symptom. A test that already passed cannot reproduce it. "
            options = self.c["options"]
        return [
            dict(role="system", content=common + task + rule),
            dict(
                role="user",
                content=json.dumps(dict(**self.c["context"], options=options)),
            ),
        ]

    def step(self, word):
        super().step(word)
        self.done = len(self.trace) == 2

    def record(self, model, backend, revision):
        audit, choice = self.trace
        return dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
            audit=audit["code"],
            audit_input=audit["input_tokens"],
            audit_output=audit["output_tokens"],
            **choice,
        )
