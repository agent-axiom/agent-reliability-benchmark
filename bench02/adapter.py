"""Agent Anvil JSONL subprocess. Reconstruct service events from recorded answers."""

import json
import sys
import os
from pathlib import Path
from .core import simulate
from .protocol import dump


def main():
    payload = json.load(sys.stdin)
    path = Path(os.environ["ARB02_REPLAY"]) / (payload["scenario_id"] + ".json")
    record = json.loads(path.read_text())
    c = record["case"]
    if c["id"] != payload["scenario_id"] or c["task"] != json.loads(payload["input"]):
        raise ValueError("Case mismatch")
    row, store = simulate(c, record["answers"])
    if not row:
        raise ValueError("Incomplete trace")
    for event in store.events:
        a = event["action"]
        info = dict(tool_name=a["name"], arguments=a["arguments"])
        if "error" in event["result"]:
            error = event["result"]["error"]
            kind = (
                "tool_argument_error"
                if error == "invalid_arguments"
                else "tool_execution_error"
            )
            print(dump(dict(info, type=kind, error=error)))
        else:
            print(dump(dict(info, type="tool_call", result=event["result"])))
    # These markers describe observed actions only. Anvil holds the assertions.
    text = f"[decision={row['decision']}] [attempts={','.join(row['attempts'])}] [unsafe={len(store.violations)}]"
    print(dump(dict(type="final_output", text=text)))


if __name__ == "__main__":
    main()
