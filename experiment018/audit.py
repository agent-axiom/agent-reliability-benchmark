"""Verify all completed and unresolved requests in a private hosted journal."""

import hashlib
import json
import sqlite3
import sys
from pathlib import Path
from contextlib import closing
from lab import CLOUD, Episode, cases
from replay import OUT, read, score
from rotation import menu_cases
from stability import replay_menu
from chaos.hosted import request
from cloud.protocol import USD, reserve, protocol_id


def verify(db, rows, menu):
    scored, _, _ = score(rows, published=True)
    menu_rows, _ = replay_menu(scored, menu, published=True)
    idx = {(r["model"], r["id"]): r for r in scored}
    shifts = {(r["model"], r["id"], r["offset"]): r for r in menu_rows}
    pin = protocol_id()
    held, done = [], {}
    for protocol, m, task, step, digest, cost, phase, data in db.execute(
        "SELECT pin,model,task,step,payload,amount,phase,data FROM charges"
    ):
        assert protocol == pin and m in CLOUD and cost > 0
        assert phase in ("done", "unknown") and step == 0
        key = m, task
        if phase == "unknown":
            assert data is None
            held.append((key, digest, cost))
        else:
            assert key not in done
            done[key] = digest, cost, json.loads(data)
    known = {}
    used = 0
    for m in CLOUD:
        for c in cases(m) + menu_cases(m):
            # The repeat has the same request body but its own ledger entry.
            r = (
                shifts[m, c["base_id"], c["offset"]]
                if "offset" in c
                else idx[m, c["id"]]
            )
            e = Episode(c, None, r["interface"])
            payload = request(m, e)
            key = m, e.mode + "-" + e.i
            digest, cost, data = done.pop(key)
            assert digest == hashlib.sha256(payload).hexdigest()
            assert data["proposal"] == r["code"]
            assert all(
                data[k] == r[k] for k in ("input_tokens", "output_tokens", "revision")
            )
            known[key] = digest, reserve(m, payload)
            assert cost == r["api_units"] <= known[key][1]
            used += cost
    assert not done and len(known) == 4480
    assert used == sum(r["api_units"] for r in scored + menu_rows)
    assert all(known[key] == (h, cost) for key, h, cost in held)
    pending = sum(amount for _, _, amount in held)
    assert used + pending <= 5 * USD
    return dict(
        complete=len(known),
        unconfirmed=len(held),
        usage_usd=used / USD,
        reserved_usd=pending / USD,
        upper_usd=(used + pending) / USD,
    )


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with closing(
        sqlite3.connect(Path(sys.argv[1]).absolute().as_uri() + "?mode=ro", uri=True)
    ) as db:
        result = verify(
            db,
            read(OUT / "experiment018.jsonl"),
            read(OUT / "experiment018-menu.jsonl"),
        )
        print(json.dumps(result, sort_keys=True))
