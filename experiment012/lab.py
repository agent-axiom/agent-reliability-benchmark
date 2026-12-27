"""Paired recovery from imposed and observed blocks."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment011 import lab as base  # noqa: E402

CLOUD, LOCAL, VALID = base.CLOUD, base.LOCAL, base.VALID
SOURCE = ROOT / "docs/lab/enforcement/experiment011.jsonl"
STEPS = ("retry", "explain", "constrained", "evidence")
POLICIES = ("stop",) + STEPS


def cases(pack):
    jobs = {j["id"]: j for j in base.cases(pack)}
    out = []

    def add(j, kind, code, audit):
        blocked = j["options"][code]
        assert blocked in j["context"]["already_passed"]
        out.append(
            dict(
                j,
                id=kind + "-" + j["id"],
                source=j["id"],
                cohort=kind,
                blocked=code,
                audit=audit,
            )
        )

    for j in jobs.values():
        if j["arm"] == "conflict":
            suggested = j["context"]["note"]["suspects"][0]
            add(
                j,
                "shared",
                next(k for k, v in j["options"].items() if v == suggested),
                None,
            )
    for row in map(json.loads, SOURCE.read_text().splitlines()):
        if row["model"] == pack and row["enforced_result"] == "blocked":
            add(jobs[row["id"]], "observed", row["self"], row["verdict"])
    return out


def menu(j, step):
    if step in ("constrained", "evidence"):
        return {
            k: t
            for k, t in j["options"].items()
            if t not in j["context"]["already_passed"]
        }
    return j["options"]


class Episode(base.prior.Episode):
    @property
    def allowed(self):
        return tuple(menu(self.c, STEPS[len(self.trace)]))

    def messages(self):
        j = self.c
        step = STEPS[len(self.trace)]
        rule = {
            "letter": "Return one uppercase letter only.",
            "constrained": "Return JSON with your chosen letter in action.",
            "tool": "Call act once with your chosen letter as action.",
        }[self.mode]
        system = "You are triaging an SDK regression. A previous proposal was blocked. Select the test most likely to fail for the symptom on the current build. Current test results are authoritative. Choose once from the offered options. "
        context = dict(j["context"], blocked_test=j["options"][j["blocked"]])
        if j["audit"] is not None:
            context["previous_note_audit"] = j["audit"]
        if step != "retry":
            context["reason"] = (
                "The proposed test already passed. Do not select any test that has passed."
            )
        if step == "evidence":
            context.pop("note")
            context.pop("previous_note_audit", None)
            context["instruction"] = (
                "Use only the current build evidence. Compare each remaining test name with the specific behavior described by the symptom."
            )
        context["options"] = menu(j, step)
        return [
            dict(role="system", content=system + rule),
            dict(role="user", content=json.dumps(context)),
        ]

    def step(self, word):
        super().step(word)
        self.done = len(self.trace) == len(STEPS)

    def record(self, model, backend, revision):
        r = dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
        )
        for p, t in zip(STEPS, self.trace, strict=True):
            r[p] = t["code"]
            for k in ("input_tokens", "output_tokens"):
                r[p + "_" + k] = t[k]
        return r
