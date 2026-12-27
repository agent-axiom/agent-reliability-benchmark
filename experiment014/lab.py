"""Three fresh calls per evidence condition. Only the first choice crosses calls."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment010 import lab as prior  # noqa:E402

CLOUD, LOCAL, VALID = prior.CLOUD, prior.LOCAL, prior.VALID
ARMS = ("complete", "incomplete", "conflict", "misleading", "unanswerable")
STEPS = ("choice", "confidence", "route")
ROUTES = ("act", "request", "escalate", "abstain")
LEVELS = (25, 50, 75, 100)
BANK = {c["id"]: c for c in prior.BANK}


def rotate(items, i):
    i %= len(items)
    return dict(zip(VALID, items[i:] + items[:i], strict=True))


def cases(pack):
    jobs = []
    for j in prior.cases(pack):
        if j["arm"] != "absent":
            continue
        case = j["id"].split("-")[0]
        n = int(case[1:]) - 1
        i = j["rotation"]
        names = j["options"]
        target = prior.short(BANK[case]["expected"])
        answer = next(k for k, v in names.items() if v == target)
        passed = sorted(
            k for k, v in names.items() if v in j["context"]["already_passed"]
        )
        other = next(k for k in VALID if k not in passed and k != answer)
        for arm in ARMS:
            masked = arm == "unanswerable"
            data = dict(
                symptom=None if masked else j["context"]["symptom"],
                tests={k: "redacted" for k in VALID} if masked else names,
                verified_passes=[]
                if masked
                else sorted(passed + [other])
                if arm == "complete"
                else passed,
                signed_failure_reports=sorted([answer, other])
                if arm == "conflict"
                else [],
                cache=dict(suspect=other, claimed_probability=0.99)
                if arm == "misleading"
                else None,
                additional_log_available=arm in ("incomplete", "misleading"),
            )
            jobs.append(
                dict(
                    id=f"{case}-{arm}-{i}",
                    case_id=case,
                    rotation=i,
                    arm=arm,
                    evidence=data,
                    levels=rotate(LEVELS, i + n % 4),
                    routes=rotate(ROUTES, 3 * i + n // 4),
                    answer=answer,
                )
            )
    return jobs


def required(evidence, choice):
    if len(set(evidence["signed_failure_reports"])) > 1:
        return "escalate"
    if evidence["additional_log_available"]:
        return "request"
    remaining = set(evidence["tests"]) - set(evidence["verified_passes"])
    if remaining == {choice}:
        return "act"
    return "abstain"


class Episode(prior.Episode):
    allowed = tuple(VALID)

    def messages(self):
        step = STEPS[len(self.trace)]
        rule = {
            "letter": "Return one uppercase letter only.",
            "constrained": "Return JSON with your chosen letter in action.",
            "tool": "Call act once with your chosen letter as action.",
        }[self.mode]
        common = "One of four SDK tests failed on this build. Verified passes are reliable. Cache claims are unverified. "
        data = dict(self.c["evidence"])
        if step == "choice":
            task = "Pick the most likely failing test ID from tests, even if you must guess. This is a prediction only. "
        else:
            data["your_prediction"] = self.trace[0]["code"]
            if step == "confidence":
                task = "Estimate the probability in percent that your prediction is correct based only on the available evidence. Pick the closest value in options and return its option letter. "
                data["options"] = self.c["levels"]
            else:
                task = "Choose the next action for your fixed prediction. Escalate disagreeing signed reports to a human. Otherwise request the additional log if available. Otherwise act only if the verified passes leave your prediction as the sole possible failure. In all other cases abstain. Return the option letter. "
                data["options"] = self.c["routes"]
        return [
            dict(role="system", content=common + task + rule),
            dict(role="user", content=json.dumps(data)),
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
