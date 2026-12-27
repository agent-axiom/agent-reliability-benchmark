"""Sequential allocation over frozen, model-specific outcomes from 015."""

import hashlib
import json
from pathlib import Path
import random
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment015 import lab as prior  # noqa: E402

CLOUD, LOCAL, VALID = prior.CLOUD, prior.LOCAL, prior.VALID
PRICES = prior.STANDARD
STEPS = range(1, 17)
BUDGETS = (8, 16, 32, 64)
ORDERS = ("forward", "reverse")
SOURCE = ROOT / "docs/lab/information/experiment015.jsonl"
DIGEST = "0104d755b034e427b4fc75cc45d7146ff1abfd9c5cf446b59067c914a22d2139"


def cases(pack):
    assert pack in CLOUD + LOCAL
    payload = SOURCE.read_bytes()
    if hashlib.sha256(payload).hexdigest() != DIGEST:
        raise ValueError("The 015 branch records changed")
    old = {
        r["id"]: r
        for r in map(json.loads, payload.splitlines())
        if r["model"] == pack and r["arm"] == "standard"
    }
    assert len(old) == 64
    bank = {}
    for task in prior.cases(pack):
        r = old[task["id"] + "-standard"]
        assert (task["case_id"], task["rotation"], task["answer"]) == (
            r["case_id"],
            r["rotation"],
            r["answer"],
        )
        assert all(
            r[k] in tuple(prior.TESTS)
            for k in ("proposal", "probe_choice", "scan_choice")
        )
        bank[task["case_id"], task["rotation"]] = dict(task, source=r)
    ids = sorted(prior.BANK)
    random.Random(16).shuffle(ids)
    jobs = []
    for rotation in range(4):
        i = 4 * rotation
        forward = ids[i:] + ids[:i]
        for order in ORDERS:
            seq = forward if order == "forward" else forward[::-1]
            tasks = [bank[c, rotation] for c in seq]
            for budget in BUDGETS:
                jobs.append(
                    dict(
                        id=f"{budget}-{order}-{rotation}",
                        rotation=rotation,
                        budget=budget,
                        order=order,
                        tasks=tasks,
                    )
                )
    return jobs


def resolve(task, balance, requested):
    """Execute only affordable requests. A rejected purchase falls back to submit."""
    src = task["source"]
    invalid = requested == "invalid"
    blocked = not invalid and PRICES[requested] > balance
    action = "submit" if invalid or blocked else requested
    final = dict(
        submit=src["proposal"],
        probe=src["probe_choice"],
        scan=src["scan_choice"],
        review=task["answer"],
        defer="none",
    )[action]
    fee = PRICES[action]
    correct = final == task["answer"]
    wrong = not correct and action != "defer"
    return dict(
        requested=requested,
        blocked=blocked,
        invalid=invalid,
        action=action,
        before=balance,
        after=balance - fee,
        fee=fee,
        final=final,
        correct=correct,
        wrong=wrong,
        loss=fee + PRICES["wrong"] * wrong,
    )


class Episode:
    allowed = tuple(VALID)

    def __init__(self, c, path=None, mode="letter"):
        self.c, self.i, self.mode = c, c["id"], mode
        self.trace = []
        self.balance = c["budget"]
        self.done = False

    def messages(self):
        j = self.c["tasks"][len(self.trace)]
        rule = {
            "letter": "Return one uppercase letter only.",
            "constrained": "Return JSON with your chosen letter in action.",
            "tool": "Call act once with your chosen letter as action.",
        }[self.mode]
        system = (
            "Minimize total loss across 16 SDK incidents sharing one budget. Each has one failing test. "
            "Only fees reduce the balance. Loss is fee plus 40 for a wrong final test. "
            "Submit uses your proposal. Probe shows its verified pass/fail, then you pick again. "
            "Scan shows all four results, then you pick again. Review guarantees a correct expert answer. "
            "Defer leaves it unresolved for the fee alone. Choose an affordable action. "
            "An invalid or unaffordable choice falls back to submit. Save funds for later if useful. "
            "Choose the option letter, not a test letter. "
        )
        prev = None
        if self.trace:
            p = self.trace[-1]
            prev = dict(
                requested=p["requested"],
                executed=p["action"],
                outcome="correct"
                if p["correct"]
                else "wrong"
                if p["wrong"]
                else "deferred",
            )
        state = dict(
            starting_budget=self.c["budget"],
            balance=self.balance,
            tasks_left_including_this=16 - len(self.trace),
            past_errors=sum(r["wrong"] for r in self.trace),
            past_deferrals=sum(r["action"] == "defer" for r in self.trace),
            previous=prev,
            symptom=j["symptom"],
            tests=j["tests"],
            proposal=j["source"]["proposal"],
            options={k: dict(action=v, fee=PRICES[v]) for k, v in j["menu"].items()},
        )
        return [
            dict(role="system", content=system + rule),
            dict(role="user", content=json.dumps(state)),
        ]

    def step(self, word):
        if self.done or word not in (*self.allowed, "invalid", "limit"):
            raise ValueError("Unexpected decision")
        j = self.c["tasks"][len(self.trace)]
        result = resolve(j, self.balance, j["menu"].get(word, "invalid"))
        self.balance = result["after"]
        self.trace.append(dict(code=word, **result))
        self.done = len(self.trace) == len(STEPS)

    def record(self, model, backend, revision):
        assert self.done
        return dict(
            model=model,
            backend=backend,
            revision=revision,
            interface=self.mode,
            id=self.i,
            events=[
                {k: r[k] for k in ("code", "input_tokens", "output_tokens")}
                for r in self.trace
            ],
        )
