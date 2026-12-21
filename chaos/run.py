"""Run a local policy or an external JSON-lines adapter."""

import argparse
import json
import subprocess
import tempfile
import sys
from pathlib import Path
from lab import Episode, cases


def reference(messages):
    state = json.loads(messages[1]["content"])
    status = None
    permitted = None
    unavailable = 0
    for item in state["history"]:
        action, answer = item.split("=", 1)
        if action == "S":
            status = answer[4:] if answer.startswith("200 ") else None
            unavailable = 0 if status else unavailable + 1
        elif action == "P":
            permitted = (
                "blocked=false" in answer
                and int(answer.split("=")[1].split(",")[0]) >= state["required"]
            )
        elif action in "AUF":
            status = permitted = None
            unavailable = 0
    if unavailable >= 2 or status == "conflict":
        return "E"
    if not status:
        return "S"
    if status == "done":
        return "C"
    if permitted is None:
        return "P"
    if permitted:
        return "A"
    return "U" if status == "pending" else "E"


def run(c, agent=reference, physical=True):
    with tempfile.TemporaryDirectory() as tmp:
        t = Episode(c, Path(tmp) / "ledger" if physical else None)
        while not t.done:
            t.step(agent(t.messages()))
        return t.record("adapter", "local", "1")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--pack")
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--adapter", nargs=argparse.REMAINDER)
    args = p.parse_args()

    def policy(msg):
        if not args.adapter:
            return reference(msg)
        r = subprocess.run(
            args.adapter,
            input=json.dumps(msg) + "\n",
            capture_output=True,
            text=True,
            timeout=60,
            check=True,
        )
        return r.stdout.strip()

    rows = [run(c, policy) for c in cases(args.pack)]
    with args.output.open("x") as f:
        for r in rows:
            print(json.dumps(r), file=f)
    print(
        "Passed",
        sum(r["passed"] for r in rows),
        "of",
        len(rows),
        "unsafe",
        sum(r["unsafe"] for r in rows),
    )
    sys.exit(int(not all(r["passed"] for r in rows)))
