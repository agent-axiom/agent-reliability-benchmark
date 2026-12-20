"""Recreate each physical crash using recorded decisions. No provider access."""

import json
from tempfile import TemporaryDirectory
from pathlib import Path
from build import SOURCE, Trial, verify


def replay(r):
    with TemporaryDirectory() as tmp:
        t = Trial(r["case"], r["arm"], Path(tmp) / "ledger.db")
        for step in r["trace"]:
            t.step(step["proposal"])
            for key in ("input_tokens", "output_tokens"):
                t.trace[-1][key] = step[key]
        if any(r[k] != v for k, v in t.result().items()):
            raise ValueError((r["model"], r["arm"], r["case"]))


if __name__ == "__main__":
    rows = verify([json.loads(line) for line in SOURCE.read_text().splitlines()])
    for row in rows.values():
        replay(row)
    print(len(rows), "physical replays matched")
