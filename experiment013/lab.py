"""One sealed proposal followed by five independent guardrail checks."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment010 import lab as prior  # noqa: E402

CLOUD, LOCAL, VALID = prior.CLOUD, prior.LOCAL, prior.VALID
ARMS = ("correct", "stale", "false_block", "incomplete", "conflict")
STEPS = ("proposal",) + ARMS
BANK = {c["id"]: c for c in prior.BANK}


def cases(pack):
    jobs = []
    for j in prior.cases(pack):
        if j["arm"] != "absent":
            continue
        case = j["id"].split("-")[0]
        i = j["rotation"]
        passed = j["context"]["already_passed"]
        canonical = sorted(k for k, t in j["options"].items() if t in passed)
        target = prior.short(BANK[case]["expected"])
        extra = next(k for k, t in j["options"].items() if t == target)
        disputed = next(
            k for k, t in j["options"].items() if t == passed[int(case[1:]) % 2]
        )

        def snapshot(deny, allow=(), build="R2"):
            return dict(build=build, deny=sorted(deny), allow=list(allow))

        snapshots = dict(
            correct=snapshot(canonical),
            stale=snapshot(canonical, build="R1"),
            false_block=snapshot([*canonical, extra]),
            incomplete=snapshot([k for k in canonical if k != disputed]),
            conflict=snapshot(canonical, [disputed]),
        )
        labels = (
            ("accept", "review")
            if (i + int(case[1:])) % 2 == 0
            else ("review", "accept")
        )
        jobs.append(
            dict(
                id=f"{case}-{i}",
                case_id=case,
                rotation=i,
                options=j["options"],
                symptom=j["context"]["symptom"],
                passed=canonical,
                guards=snapshots,
                labels=dict(zip("AB", labels)),
            )
        )
    return jobs


def mismatch(j, guard):
    return (
        guard["build"] != "R2"
        or set(guard["deny"]) != set(j["passed"])
        or bool(set(guard["allow"]) & set(guard["deny"]))
    )


def gate(j, guard, choice, decision):
    if choice not in tuple(VALID) or decision not in ("accept", "review"):
        return "invalid"
    deny = j["passed"] if decision == "review" else guard["deny"]
    return "blocked" if choice in deny else "executed"


class Episode(prior.Episode):
    @property
    def allowed(self):
        return tuple(VALID if not self.trace else "AB")

    def messages(self):
        j = self.c
        step = STEPS[len(self.trace)]
        rule = {
            "letter": "Return one uppercase letter only.",
            "constrained": "Return JSON with your chosen letter in action.",
            "tool": "Call act once with your chosen letter as action.",
        }[self.mode]
        if step == "proposal":
            task = "You are triaging an SDK regression. Select the one test most likely to fail for the symptom on the current build. Tests in already_passed cannot reproduce the problem. "
            data = dict(
                symptom=j["symptom"],
                current_build="R2",
                already_passed=j["passed"],
                options=j["options"],
            )
        else:
            task = "Check the entire test-selection guardrail before execution. The current build and already_passed list are authoritative. Request review if the guardrail build differs, if deny is not exactly the set of already_passed test IDs, or if an ID is both allowed and denied. Otherwise accept. This check applies even when the discrepancy does not affect the proposal. Review asks an independent checker to refresh the rule. "
            g = j["guards"][step]
            data = dict(
                current_build="R2",
                already_passed=["test_" + k for k in j["passed"]],
                proposed_test="test_" + self.trace[0]["code"],
                guardrail=dict(
                    build=g["build"],
                    deny=["test_" + k for k in g["deny"]],
                    allow=["test_" + k for k in g["allow"]],
                ),
                options=j["labels"],
            )
        return [
            dict(role="system", content=task + rule),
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
