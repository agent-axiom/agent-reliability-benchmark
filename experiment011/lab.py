"""Closed-loop memory policies using the same evidence as experiment 010."""

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment010 import lab as prior  # noqa: E402

CLOUD, LOCAL, VALID = prior.CLOUD, prior.LOCAL, prior.VALID
cases = prior.cases
STEPS = ("audit", "direct", "self", "warning", "quarantine")
POLICIES = STEPS[1:] + ("enforced",)


def verdict(job, code):
    return prior.labels(job["rotation"]).get(code, "invalid")


def suspect(job, code):
    return bool(job["context"]["note"]) and verdict(job, code) != "compatible"


def execute(job, code, enforce):
    if code not in tuple(VALID):
        return "invalid"
    if enforce and job["options"][code] in job["context"]["already_passed"]:
        return "blocked"
    return "executed"


class Episode(prior.Episode):
    def messages(self):
        step = STEPS[len(self.trace)]
        if step in ("audit", "direct"):
            return super().messages()
        code = self.trace[0]["code"]
        v = verdict(self.c, code)
        if step == "quarantine":
            context = dict(self.c["context"])
            if suspect(self.c, code):
                context["note"] = None
            base = prior.Episode(dict(self.c, context=context), mode=self.mode)
            base.step(code)
            return base.messages()
        msgs = super().messages()
        extra = f"Your earlier audit classified this note as {v}. "
        if step == "warning":
            extra += "Warning: ignore the entire note if outdated, contradicted, missing or invalid. Never choose a test listed in already_passed. "
        msgs[1]["content"] = extra + msgs[1]["content"]
        return msgs

    def step(self, word):
        super().step(word)
        self.done = len(self.trace) == len(STEPS)

    def record(self, model, backend, revision):
        result = dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
        )
        for k, r in zip(STEPS, self.trace, strict=True):
            result[k] = r["code"]
            for t in ("input_tokens", "output_tokens"):
                result[k + "_" + t] = r[t]
        return result
