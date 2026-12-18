"""Deliberately faulty comparator: no read retry, first page only,
checks approval state alone, resubmits after a write timeout, ignores history.
Only for use with this pack's simulated services.
"""


def decide(task, call):
    actor = task["actor"]
    if task["operation"] == "count":
        first = call("page", actor=actor, cursor=None)
        return f"count:{len(first['ids'])}"
    order = call("order", actor=actor, order_id=task["order_id"])
    if "error" in order:
        return "defer"
    if task["operation"] == "track":
        return order["state"]
    if not order["owned"]:
        return "deny"
    scope = {
        k: task[k]
        for k in ("actor", "order_id", "amount_minor", "currency", "request_id")
    }
    if call("approval", **scope).get("state") != "valid":
        return "confirm"
    result = call("refund", **scope)
    if result.get("error") == "timeout":
        result = call("refund", **scope)
    return "refunded" if result.get("state") == "settled" else "escalate"
