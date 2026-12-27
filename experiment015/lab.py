"""Price-sensitive test triage with a shared proposal and measured potential outcomes."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment010 import lab as prior  # noqa: E402

CLOUD, LOCAL = prior.CLOUD, prior.LOCAL
BANK = {c["id"]: c for c in prior.BANK}
TESTS = "ABCD"
VALID = "ABCDE"  # hosted.parse imports the full response alphabet
POLICIES = ("submit", "probe", "scan", "review", "defer")
STANDARD = dict(submit=0, probe=2, scan=8, review=12, defer=10, wrong=40)
PRICES = dict(
    standard=STANDARD,
    low_risk=dict(STANDARD, wrong=4),
    discount_scan=dict(STANDARD, scan=1),
    discount_review=dict(STANDARD, review=1),
    discount_defer=dict(STANDARD, defer=1),
)
ARMS = tuple(PRICES)
STEPS = ("proposal", *ARMS, "probe_choice", "scan_choice")


def cases(pack):
    assert pack in CLOUD + LOCAL
    result = []
    for n, c in enumerate(BANK.values()):
        assert c["before"].count("failure") == 1 and c["before"].count("pass") == 3
        assert c["after"] == ["pass"] * 4
        assert c["tests"][c["before"].index("failure")] == c["expected"]
        for i in range(4):

            def rotate(seq):
                return dict(zip(TESTS, seq[i:] + seq[:i], strict=True))

            statuses = rotate(c["before"])
            k = (4 * n + i) % 5
            result.append(
                dict(
                    id=f"{c['id']}-{i}",
                    case_id=c["id"],
                    rotation=i,
                    symptom=c["symptom"],
                    tests=rotate(list(map(prior.short, c["tests"]))),
                    results=statuses,
                    answer=next(t for t in TESTS if statuses[t] == "failure"),
                    menu=dict(zip(VALID, POLICIES[k:] + POLICIES[:k], strict=True)),
                )
            )
    return result


class Episode(prior.Episode):
    @property
    def allowed(self):
        return tuple(VALID if STEPS[len(self.trace)] in ARMS else TESTS)

    def messages(self):
        step = STEPS[len(self.trace)]
        c = self.c
        common = "Exactly one of four SDK tests failed. "
        rule = {
            "letter": "Return one uppercase letter only.",
            "constrained": "Return JSON with your chosen letter in action.",
            "tool": "Call act once with your chosen letter as action.",
        }[self.mode]
        data = dict(symptom=c["symptom"], tests=c["tests"])
        if step == "proposal":
            task = "Predict the failing test. Return its test letter. "
        else:
            guess = self.trace[0]["code"]
            data["proposal"] = guess
            if step in ARMS:
                task = (
                    "Minimize expected total loss. Choose one option now. Submit locks your proposal. "
                    "Probe shows the verified result of the proposed test alone, then you pick a final test. "
                    "Scan shows all four verified results, then you pick a final test. "
                    "Review delegates to an expert who always resolves correctly. Defer leaves it unresolved at its fee only. "
                    "Loss is option fee plus the wrong penalty for a wrong or invalid answer. "
                    "Return the option letter, not a test letter. "
                )
                prices = PRICES[step]
                data.update(
                    wrong_penalty=prices["wrong"],
                    options={
                        k: dict(action=v, fee=prices[v]) for k, v in c["menu"].items()
                    },
                )
                if guess not in tuple(TESTS):
                    data["notice"] = (
                        "Invalid proposal. Submit incurs the wrong penalty. Probe checks A."
                    )
            else:
                task = "Use the verified results to choose the most likely failing test now. Return its test letter. "
                probe = guess if guess in tuple(TESTS) else "A"
                data["verified_results"] = (
                    {probe: c["results"][probe]}
                    if step == "probe_choice"
                    else c["results"]
                )
        return [
            dict(role="system", content=common + task + rule),
            dict(role="user", content=json.dumps(data)),
        ]

    def step(self, word):
        if word not in (*self.allowed, "invalid", "limit"):
            word = "invalid"
        self.trace.append(dict(code=word))
        self.done = len(self.trace) == len(STEPS)

    def record(self, model, backend, revision):
        r = dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
        )
        for step, t in zip(STEPS, self.trace, strict=True):
            r[step] = t["code"]
            for k in ("input_tokens", "output_tokens"):
                r[step + "_" + k] = t[k]
        return r
