"""Verify a private hosted ledger against the published (or staged) dataset locally."""

import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from contextlib import closing
from lab import CLOUD, Episode, cases
from replay import DATA, EVENT, read, index, restore, grade
from chaos.hosted import request
from cloud.protocol import USD, reserve, protocol_id


def verify(db, rows):
    idx = index(rows, 5120)
    charges = db.execute(
        "SELECT pin, model, task, step, payload, amount, phase, data FROM charges"
    ).fetchall()
    pin = protocol_id()
    pending, completed = [], {}
    for protocol, model, task, step, payload, amount, phase, data in charges:
        assert protocol == pin and model in CLOUD and amount > 0
        assert phase in ("done", "unknown"), "Unfinished or halted run"
        key = model, task, step
        if phase == "unknown":
            assert data is None
            pending.append((key, payload, amount))
        else:
            assert key not in completed
            completed[key] = payload, amount, json.loads(data)
    assert len(completed) == 2048
    used = 0
    bounds = {}
    for m in CLOUD:
        for job in cases(m):
            raw = restore(idx, m, job)
            e = Episode(job, None, raw["interface"])
            for i, row in enumerate(grade(raw, job)):
                assert idx[m, row["id"]] == row
                key = m, e.mode + "-" + e.i, i
                payload = request(m, e)
                digest, amount, response = completed.pop(key)
                assert hashlib.sha256(payload).hexdigest() == digest
                bounds[key] = digest, reserve(m, payload)
                assert response["revision"] == row["revision"]
                assert response["proposal"] == row["code"]
                assert all(response[k] == row[k] for k in EVENT if k != "code")
                assert amount == row["api_units"] <= bounds[key][1]
                used += amount
                e.step(row["code"])
                assert e.balance == row["after"]
    assert not completed
    assert all((digest, amount) == bounds[key] for key, digest, amount in pending)
    held = sum(amount for _, _, amount in pending)
    assert used == sum(r["api_units"] for r in rows)
    assert used + held <= 5 * USD
    return dict(
        done=len(bounds),
        unknown=len(pending),
        usage_usd=used / USD,
        held_usd=held / USD,
        upper_usd=(used + held) / USD,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with closing(
        sqlite3.connect(Path(sys.argv[1]).absolute().as_uri() + "?mode=ro", uri=True)
    ) as db:
        print(json.dumps(verify(db, read(DATA)), sort_keys=True))
