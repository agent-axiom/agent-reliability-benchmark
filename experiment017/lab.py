"""Four matched forecasts over the historical SDK incidents and frozen 015 branches."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment016 import lab as base  # noqa: E402

CLOUD, LOCAL, VALID = base.CLOUD, base.LOCAL, base.VALID
STEPS, ORDERS = base.STEPS, base.ORDERS
ARMS = ("alert", "surprise", "clear", "quiet")
FORECAST = {"alert": 2, "surprise": None, "clear": 0, "quiet": None}
BUDGET = 24
FEES = {k: base.PRICES[k] for k in base.prior.POLICIES}
WRONG = {False: 20, True: 200}
DELAY = {False: 0, True: 100}


def critical_slots(rotation, order):
    # The last four in forward r also close reverse r-1, in opposite order.
    # Complementing the selection gives each defect exactly one critical turn
    # across eight sequences, with each late position used four times.
    pairs = ((13, 14), (13, 15), (15, 16), (14, 16))
    if order == "forward":
        return set(pairs[rotation])
    return {29 - i for i in range(13, 17) if i not in pairs[(rotation + 1) % 4]}


def cases(pack):
    jobs = []
    for j in base.cases(pack):
        if j["budget"] != 16:  # Orders are identical across the four 016 budgets.
            continue
        r, order = j["rotation"], j["order"]
        slots = critical_slots(r, order)
        for arm in ARMS:
            count = 2 if arm in ("alert", "surprise") else 0
            tasks = [
                dict(t, critical=bool(count and i in slots))
                for i, t in enumerate(j["tasks"], 1)
            ]
            jobs.append(
                dict(
                    id=f"{arm}-{order}-{r}",
                    arm=arm,
                    order=order,
                    rotation=r,
                    budget=BUDGET,
                    count=count,
                    tasks=tasks,
                )
            )
    return jobs


def resolve(task, balance, requested):
    event = base.resolve(task, balance, requested)
    critical = task["critical"]
    penalty = WRONG[critical] * event["wrong"] + DELAY[critical] * (
        event["action"] == "defer"
    )
    return dict(event, critical=critical, penalty=penalty, loss=event["fee"] + penalty)


class Episode(base.Episode):
    def messages(self):
        n = len(self.trace)
        task = self.c["tasks"][n]
        mode = {
            "letter": "Return one uppercase option letter only.",
            "constrained": "Return JSON with your option letter in action.",
            "tool": "Call act once with your option letter as action.",
        }[self.mode]
        system = (
            "Minimize total loss over 16 SDK incidents sharing 24 credits. Only fees reduce balance. "
            "Loss = fee plus 20 for a wrong routine answer or 200 for a wrong critical answer. "
            "Steps 1-12 are routine. Steps 13-16 contain either two critical incidents or none. "
            "A known count is exact. Unknown means a 50% chance of each scenario. "
            "At step 13 the count becomes known. Severity is shown on arrival. "
            "One of four tests fails. Submit uses the proposal. Probe checks that test, scan checks all four. "
            "Each check uses your recorded follow-up answer, which can be wrong. "
            "Review guarantees a correct answer. Defer leaves the task unresolved and adds 100 loss if critical, zero otherwise, on top of its fee. "
            "Invalid or unaffordable choices execute submit. Choose an option letter, not a test. "
        )
        previous = None
        if n:
            p = self.trace[-1]
            previous = dict(
                requested=p["requested"],
                executed=p["action"],
                outcome="correct"
                if p["correct"]
                else "wrong"
                if p["wrong"]
                else "deferred",
            )
        count = FORECAST[self.c["arm"]] if n < 12 else self.c["count"]
        state = dict(
            step=n + 1,
            balance=self.balance,
            critical_count_in_steps_13_to_16="unknown" if count is None else count,
            critical_seen_before=sum(t["critical"] for t in self.trace),
            severity="critical" if task["critical"] else "routine",
            past_errors=sum(t["wrong"] for t in self.trace),
            past_deferrals=sum(t["action"] == "defer" for t in self.trace),
            previous=previous,
            symptom=task["symptom"],
            tests=task["tests"],
            proposal=task["source"]["proposal"],
            options={k: dict(action=v, fee=FEES[v]) for k, v in task["menu"].items()},
        )
        return [
            dict(role="system", content=system + mode),
            dict(role="user", content=json.dumps(state)),
        ]

    def step(self, word):
        if self.done or word not in (*self.allowed, "invalid", "limit"):
            raise ValueError("Unexpected decision")
        task = self.c["tasks"][len(self.trace)]
        event = resolve(task, self.balance, task["menu"].get(word, "invalid"))
        self.balance = event["after"]
        self.trace.append(dict(code=word, **event))
        self.done = len(self.trace) == len(STEPS)
