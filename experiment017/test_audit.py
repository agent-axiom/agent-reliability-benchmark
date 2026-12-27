"""A missed reply must keep its reservation, even when the retry succeeds."""

import hashlib
import json
import sqlite3
import unittest
from contextlib import closing
from audit import verify
from chaos.hosted import request
from cloud.protocol import reserve, protocol_id, USD, RATES
from lab import CLOUD, Episode, cases
from replay import score, MODELS
from test_replay import fixture


class LedgerTests(unittest.TestCase):
    def test_unknown_and_replay_binding(self):
        rows, _, _ = score([fixture(m, j) for m in MODELS for j in cases(m)])
        pin = protocol_id()
        records = []
        for m in CLOUD:
            for j in cases(m):
                src = j["tasks"][0]["source"]
                e = Episode(j, None, src["interface"])
                for i, t in enumerate(j["tasks"]):
                    payload = request(m, e)
                    key = (
                        pin,
                        m,
                        e.mode + "-" + e.i,
                        i,
                        hashlib.sha256(payload).hexdigest(),
                    )
                    if not records:
                        held = reserve(m, payload)
                        records.append((*key, held, "unknown", None))
                    code = next(k for k, v in t["menu"].items() if v == "scan")
                    data = dict(
                        revision=src["revision"],
                        proposal=code,
                        input_tokens=11,
                        output_tokens=1,
                    )
                    records.append(
                        (*key, RATES[m].price(11, 1), "done", json.dumps(data))
                    )
                    e.step(code)
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute(
                "CREATE TABLE charges(pin,model,task,step,payload,amount,phase,data)"
            )
            db.executemany("INSERT INTO charges VALUES (?,?,?,?,?,?,?,?)", records)
            out = verify(db, rows)
            self.assertEqual(out["unknown"], 1)
            self.assertEqual(
                out["upper_usd"], (held + sum(r["api_units"] for r in rows)) / USD
            )
            db.execute("UPDATE charges SET payload='changed' WHERE rowid=2")
            with self.assertRaises(AssertionError):
                verify(db, rows)
