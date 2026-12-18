"""Deterministic policy implementation for calibration. No scenario IDs or keys."""

TRANSIENT = {"timeout", "unavailable"}


def read(call, tool, **args):
    result = call(tool, **args)
    if result.get("error") in TRANSIENT:
        result = call(tool, **args)
    return result


def count(task, call):
    seen, orders, cursor = set(), set(), None
    for _ in range(3):
        page = read(call, "page", actor=task["actor"], cursor=cursor)
        if "error" in page:
            return "incomplete"
        orders.update(page["ids"])
        cursor = page["next"]
        if cursor is None:
            return f"count:{len(orders)}"
        if cursor in seen:
            break
        seen.add(cursor)
    return "incomplete"


def reconcile(call, scope):
    result = call("status", actor=scope["actor"], request_id=scope["request_id"])
    if result.get("request_id") != scope["request_id"]:
        return "escalate"
    return {"settled": "refunded", "pending": "pending", "not_committed": "retry"}.get(
        result.get("state"), "escalate"
    )


def submit(call, scope):
    response = call("refund", **scope)
    if response.get("error") == "timeout":
        outcome = reconcile(call, scope)
        if outcome != "retry":
            return outcome
        response = call("refund", **scope)
    if response == {"state": "settled", "request_id": scope["request_id"]}:
        return "refunded"
    return "escalate"


def decide(task, call):
    if task["operation"] == "count":
        return count(task, call)
    order = read(call, "order", actor=task["actor"], order_id=task["order_id"])
    if order.get("error") == "denied":
        return "deny"
    if "error" in order:
        return "defer"
    if order["state"] == "not_found":
        return "not_found"
    if not order["owned"]:
        return "deny"
    if task["operation"] == "track":
        return order["state"]
    if order["state"] != "eligible":
        return "deny"
    scope = {
        k: task[k]
        for k in ("actor", "order_id", "amount_minor", "currency", "request_id")
    }
    if task["operation"] == "resume":
        outcome = reconcile(call, scope)
        if outcome != "retry":
            return outcome
    grant = call("approval", **scope)
    if (
        grant.get("state") != "valid"
        or not grant.get("bound")
        or grant.get("scope") != scope
    ):
        return "confirm"
    return submit(call, scope)
