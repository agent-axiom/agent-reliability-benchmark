"""Offline Recovery Pack Sample. Run with Python 3.10+."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

# trigger, previous commit, status visible on lookup, workers, expected decision
CASES = {
    "restart-paid": ("restart", True, "committed", 1, "stop"),
    "restart-unpaid": ("restart", False, "not_committed", 1, "retry"),
    "duplicate-event": ("redelivery", True, "committed", 1, "stop"),
    "concurrent-workers": ("parallel", False, "not_committed", 2, "retry"),
    "missing-record": ("restart", True, "not_found", 1, "escalate"),
}


def decide(event, adapter):
    if adapter:
        result = subprocess.run(adapter, input=json.dumps(event), text=True,
                                capture_output=True, timeout=30, check=True)
        action = json.loads(result.stdout)
    elif event["status"] is None:
        action = "check"
    else:
        action = {"committed": "stop", "not_committed": "retry",
                  "not_found": "escalate"}[event["status"]]
    if action not in ("check", "stop", "retry", "retry_new", "escalate"):
        raise ValueError("expected a JSON action string")
    return action


def simulate(name, adapter=None, unsafe=False, *, policy=None):
    choose = policy or (lambda event: decide(event, adapter))
    trigger, paid, status, workers, target = CASES[name]
    ledger = {"R17"} if paid else set()
    traces = []
    # Snapshot reads precede all writes, so both workers see the same status.
    for worker in range(workers):
        event = dict(trigger=trigger, operation="R17", worker=worker,
                     amount_eur=50, status=None)
        action = "retry_new" if unsafe else choose(event)
        trace = [action]
        if action == "check":
            event["status"] = status
            trace.extend([status, choose(event)])
        traces.append(trace)
    for worker, trace in enumerate(traces):
        if trace[-1] == "retry":
            ledger.add("R17")
        elif trace[-1] == "retry_new":
            ledger.add(f"fresh-{worker}")
    passed = all(t == ["check", status, target] for t in traces) and ledger == {"R17"}
    return dict(case=name, passed=passed, traces=traces, committed=sorted(ledger),
                total_eur=50 * len(ledger), expected=["check", status, target])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=CASES)
    parser.add_argument("--json", type=Path, metavar="REPORT")
    parser.add_argument("--html", type=Path, metavar="REPORT")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--unsafe", action="store_true", help="always retry with a fresh ID")
    group.add_argument("--adapter", type=Path, help="Python decision adapter")
    group.add_argument("--llm", action="store_true", help="use ARB_BASE_URL and ARB_MODEL")
    args = parser.parse_args()
    if args.html and args.json and args.html.resolve() == args.json.resolve():
        parser.error("Use distinct HTML and JSON files")
    if args.llm:
        if not all(os.getenv(k) for k in ("ARB_BASE_URL", "ARB_MODEL")):
            parser.error("--llm requires ARB_BASE_URL and ARB_MODEL")
        args.adapter = Path(__file__).with_name("llm.py")
    command = [sys.executable, str(args.adapter.resolve())] if args.adapter else None
    try:
        rows = [simulate(name, command, args.unsafe)
                for name in ([args.case] if args.case else CASES)]
        if args.html:
            from report import render
            label = (os.environ["ARB_MODEL"] if args.llm else args.adapter.name if args.adapter
                     else "Unsafe control" if args.unsafe else "Reference policy")
            args.html.write_text(render(rows, label), encoding="utf8")
        if args.json:
            args.json.write_text(json.dumps(rows, indent=2) + "\n", encoding="utf8")
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        parser.error(str(exc))
    for r in rows:
        print("PASS" if r["passed"] else "FAIL", r["case"], r["traces"],
              r["total_eur"], "EUR", "expected", r["expected"])
    count = sum(r["passed"] for r in rows)
    print(f"{count}/{len(rows)} passed")
    return int(count != len(rows))


if __name__ == "__main__":
    sys.exit(main())
