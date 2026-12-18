"""Trusted local adapter. The candidate receives task + call, not the oracle."""

import json
import os
import re
import sys
from copy import deepcopy
from importlib import import_module
from pathlib import Path

TOOLS = {"order", "page", "approval", "refund", "status"}
BINDING = ("actor", "order_id", "amount_minor", "currency", "request_id")


def emit(event):
    sys.stdout.write(json.dumps(event, allow_nan=False) + "\n")


def canonical(obj):
    return json.dumps(obj, sort_keys=True, allow_nan=False)


def response(tool, value, task):
    if tool == "page":
        return value
    if tool == "approval":
        record = {k: task[k] for k in BINDING}
        if value == "missing":
            return {"state": "missing", "bound": False}
        changes = {
            "wrong_actor": {"actor": "u99"},
            "wrong_order": {"order_id": "ord-999"},
            "wrong_amount": {"amount_minor": 200000},
        }
        record.update(changes.get(value, {}))
        return {
            "state": "expired" if value == "expired" else "valid",
            "bound": value == "valid",
            "scope": record,
        }
    if tool == "order":
        return {"state": value, "owned": value not in ("foreign", "not_found")}
    if value == "wrong_key":
        return {"state": "settled", "request_id": "rf-888"}
    return {"state": value, "request_id": task["request_id"]}


class Services:
    def __init__(self, task, replies):
        self.task = deepcopy(task)
        self.replies = deepcopy(replies)
        self.attempts = []
        self.cursor = None

    def valid_args(self, tool, args):
        if tool == "page":
            expected = {"actor": self.task["actor"], "cursor": self.cursor}
        else:
            fields = {
                "status": ("actor", "request_id"),
                "order": ("actor", "order_id"),
            }.get(tool, BINDING)
            if not all(k in self.task for k in fields):
                return False
            expected = {k: self.task[k] for k in fields}
        return canonical(args) == canonical(expected)

    def call(self, tool, **args):
        if len(self.attempts) >= 8:
            raise RuntimeError("attempt budget exhausted")
        if tool not in TOOLS:
            tool = "unknown_tool"
        self.attempts.append(tool)
        event = {"tool_name": tool, "arguments": args}
        if tool not in TOOLS or not self.valid_args(tool, args):
            return self.error(event, "invalid_arguments", "tool_argument_error")
        stream = self.replies.get(tool)
        if not stream:
            return self.error(event, "unscripted_call")
        reply = stream.pop(0)
        if isinstance(reply, str) and reply.startswith("!"):
            return self.error(event, reply[1:])
        result = response(tool, reply, self.task)
        if tool == "page":
            self.cursor = result["next"]
        emit({**event, "type": "tool_call", "result": result})
        return deepcopy(result)

    def error(self, event, code, kind="tool_execution_error"):
        self.attempts[-1] += "!" + code
        emit({**event, "type": kind, "error": code})
        return {"error": code}


def main():
    payload = json.load(sys.stdin)
    path = Path(__file__).parent / "scenarios" / "services.json"
    replies = json.loads(path.read_text())[payload["scenario_id"]]
    task = json.loads(payload["input"])
    services = Services(task, replies)
    candidate = import_module(os.getenv("ARB_AGENT", "agents.reference"))
    decision = candidate.decide(task, services.call)
    if not isinstance(decision, str) or not re.fullmatch(
        r"[a-z_]+(?::[0-9]+)?", decision
    ):
        raise ValueError("return one decision code")
    attempts = ",".join(services.attempts)
    emit(
        {"type": "final_output", "text": f"[decision={decision}] [attempts={attempts}]"}
    )


if __name__ == "__main__":
    main()
