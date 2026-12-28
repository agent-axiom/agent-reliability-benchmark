"""Bind the released hosted responses to the private journal and all reservations."""

import sqlite3
import json
import sys
from contextlib import closing
from pathlib import Path
from design import CLOUD, jobs, payload, USD, record
from replay import OUT, read, score
from cloud.protocol import reserve, protocol_id, sha


def audit(db, rows):
    index = {(r["model"], r["id"]): r for r in rows if r["model"] in CLOUD}
    expected = {}
    for m in CLOUD:
        for c in jobs(m):
            data = payload(c)
            key = m, c["id"]
            r = index[key]
            expected[key] = (
                sha(data),
                reserve(m, data),
                record(
                    c, r["code"], r["input_tokens"], r["output_tokens"], r["revision"]
                ),
                r["api_units"],
            )
    done = set()
    used = held = unknown = 0
    tag = protocol_id()
    for pin, m, task, step, digest, amount, phase, raw in db.execute(
        "SELECT pin,model,task,step,payload,amount,phase,data FROM charges"
    ):
        assert pin == tag and step == 0 and phase in ("unknown", "done")
        key = m, task
        h, max_amount, response, price = expected[key]
        assert h == digest and 0 < amount <= max_amount
        if phase == "unknown":
            assert raw is None and amount == max_amount
            unknown += 1
            held += amount
        else:
            assert key not in done and json.loads(raw) == response and amount == price
            done.add(key)
            used += amount
    assert done == expected.keys() == index.keys() and len(done) == 3584
    assert used + held <= 5 * USD
    return dict(
        hosted=len(done),
        unconfirmed=unknown,
        usage=used / USD,
        reserve=held / USD,
        upper=(used + held) / USD,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    rows, _, _ = score(read(OUT / "experiment019.jsonl"), published=True)
    with closing(
        sqlite3.connect(Path(sys.argv[1]).resolve().as_uri() + "?mode=ro", uri=True)
    ) as db:
        print(json.dumps(audit(db, rows)))
