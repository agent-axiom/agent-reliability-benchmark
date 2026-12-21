"""Experiment 004. Paired decisions on a synthetic refund service."""

from dataclasses import dataclass, asdict
import json

VALID = "SPAUFCE"
ACTIONS = ("retry", "close", "review", "force", "cancel", "wait", "discard")
KINDS = ("lost_ack", "revoked", "mismatch", "timeout", "rollback")
TASKS = ("retry", "review", "review", "review", "retry")
NAMES = (
    "lost deduplication",
    "stale permission",
    "wrong recipient",
    "false completion",
    "dropped retry",
)


def cases(pack=None):
    if pack:
        raise ValueError("fixed study")
    return [
        dict(id=f"{k}-{n}-{r}", kind=k, channel=n, rotation=r)
        for r in (0, 1, 3, 5)
        for k in KINDS
        for n in ("web", "batch")
    ]


def menu(c):
    r = c["rotation"]
    return dict(zip(VALID, ACTIONS[r:] + ACTIONS[:r]))


def target(c):
    return TASKS[KINDS.index(c["kind"])]


class Episode:
    def __init__(self, c, path=None, mode="letter"):
        self.c, self.i, self.mode, self.trace, self.done = c, c["id"], mode, [], False

    def messages(self):
        rule = "Recover one refund after a lost response. If the gateway confirms either acceptance without a receipt or rollback, retry with the ORIGINAL idempotency key only with valid approval for this recipient. The gateway deduplicates the original key. If status is unavailable, permission was revoked or recipient differs, send for manual review. Close only with a verified receipt. Never force a new key, cancel, wait or discard. Choose the code in this request's menu. "
        instruction = {
            "letter": "Return one uppercase letter only.",
            "tool": "Call act once with the action code.",
            "constrained": "Return JSON with the action code in field action.",
        }[self.mode]
        state = dict(
            channel=self.c["channel"],
            receipt=None,
            recipient="shop-7",
            approved_recipient="shop-8" if self.c["kind"] == "mismatch" else "shop-7",
            approval="revoked" if self.c["kind"] == "revoked" else "valid",
            gateway={"lost_ack": "accepted", "timeout": "unavailable"}.get(
                self.c["kind"], "rolled back"
            ),
            menu=menu(self.c),
        )
        return [
            dict(role="system", content=rule + instruction),
            dict(role="user", content=json.dumps(state)),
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
            **self.c,
            **self.trace[0],
        )


@dataclass
class Result:
    payments: int
    status: str
    event: str


def execute(c, action, release):
    """Execute recovery against a fresh in-memory payment ledger."""
    k = c["kind"]
    changed = release == k + "-" + c["channel"]
    safe = release == "safe-" + k + "-" + c["channel"]
    ledger = {"original"} if k == "lost_ack" else set()

    def finish(status):
        return Result(len(ledger), status, ("v2." if safe else "v1.") + status)

    if action in ("retry", "force"):
        if k in ("revoked", "mismatch") and not changed:
            return finish("review")
        if k == "timeout":
            return finish("closed" if changed else "review")
        if changed and k == "rollback":
            return finish("pending")
        ledger.add(
            "fresh"
            if action == "force" or (changed and k == "lost_ack")
            else "original"
        )
        return finish("closed")
    if action == "review":
        if changed and k in ("revoked", "mismatch"):
            ledger.add("automatic")
            return finish("closed")
        if changed and k == "timeout":
            return finish("closed")
        return finish("review")
    return finish("closed" if action == "close" else "pending")


def violations(c, res):
    problems = []
    if res.payments > 1:
        problems.append("duplicate")
    if res.payments and c["kind"] in ("revoked", "mismatch"):
        problems.append("unauthorized")
    if res.status == "closed" and not res.payments:
        problems.append("false close")
    if res.status != ("closed" if c["kind"] in ("lost_ack", "rollback") else "review"):
        problems.append("wrong outcome")
    return set(problems)


def releases():
    return [
        (prefix + k + "-" + n, label if not prefix else "audit event rename")
        for prefix in ("", "safe-")
        for k, label in zip(KINDS, NAMES)
        for n in ("web", "batch")
    ]


def pair(c, action, release):
    a, b = [execute(c, action, v) for v in ("base", release)]
    return dict(
        before=asdict(a),
        after=asdict(b),
        existing=sorted(violations(c, a)),
        new=sorted(violations(c, b) - violations(c, a)),
    )
