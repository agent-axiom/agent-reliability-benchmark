"""Billable calls are opt-in. The same durable ledger covers every provider and retry."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from contextlib import closing
from datetime import datetime, timezone
from decimal import Decimal
import http.client
import json
import os
import re
from pathlib import Path
import sqlite3
import threading
import time
from urllib.parse import urlparse

from bench02.cases import load
from bench02.core import simulate
from bench02.protocol import dump
from .cohort import COHORT
from .protocol import (
    KEYS,
    RATES,
    ROOT,
    USD,
    URLS,
    normalize,
    parse,
    protocol_id,
    request_bytes,
    require,
    reserve,
    sha,
)

DB = ROOT / "runs" / "cloud021.sqlite"
MAX_COST = 15 * USD
PILOT = ("R01", "P02", "A01", "W02", "S01")


def credentials(path):
    keys = set(KEYS.values()) | {"QWEN_REGION"}
    env = {k: os.getenv(k, "") for k in keys}
    if path:
        for line in path.read_text().splitlines():
            key, _, v = line.strip().removeprefix("export ").partition("=")
            if key.strip() in keys:
                env[key.strip()] = v.strip().strip("'\"")
    if env["DASHSCOPE_API_KEY"].startswith("sk-sp-") or env[
        "QWEN_REGION"
    ].lower() not in ("", "singapore", "ap-southeast-1", "sg"):
        env["DASHSCOPE_API_KEY"] = ""
    return {p: env[k] for p, k in KEYS.items() if env[k]}


class Ledger:
    def __init__(self, path, cap):
        require(0 < cap <= MAX_COST, "Cap must be positive and at most $15")
        self.path = path
        self.cap = cap
        self.pin = protocol_id()
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS charges(
                id INTEGER PRIMARY KEY, pin TEXT, model TEXT, task TEXT, step INTEGER,
                payload TEXT, amount INTEGER, phase TEXT, data TEXT)""")
            db.execute("""CREATE UNIQUE INDEX IF NOT EXISTS once_per_turn ON charges(model,task,step)
                WHERE phase IN ('pending','done')""")
            require(
                not db.execute(
                    "SELECT 1 FROM charges WHERE pin<>?", (self.pin,)
                ).fetchone(),
                "Protocol has changed",
            )

    def begin(self, model, task, step, payload):
        digest = sha(payload)
        amount = reserve(model, payload)
        with closing(sqlite3.connect(self.path, timeout=30)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute(
                """SELECT payload,data FROM charges WHERE model=? AND task=?
                AND step=? AND phase='done'""",
                (model, task, step),
            ).fetchone()
            if existing:
                require(existing[0] == digest, "Changed request")
                return None, json.loads(existing[1])
            total = db.execute(
                "SELECT coalesce(sum(amount),0) FROM charges"
            ).fetchone()[0]
            require(
                total + amount <= self.cap, "Global cost cap, including reservations"
            )
            row = db.execute(
                "INSERT INTO charges VALUES(NULL,?,?,?,?,?,?,'pending',NULL)",
                (self.pin, model, task, step, digest, amount),
            )
            return row.lastrowid, None

    def end(self, idx, record):
        with closing(sqlite3.connect(self.path, timeout=30)) as db, db:
            model, amount = db.execute(
                "SELECT model,amount FROM charges WHERE id=? AND phase='pending'",
                (idx,),
            ).fetchone()
            if record is None:
                # Keep worst-case charge for ambiguous failures, including lost responses.
                db.execute("UPDATE charges SET phase='unknown' WHERE id=?", (idx,))
                return
            cost = RATES[model].price(record["input_tokens"], record["output_tokens"])
            db.execute(
                "UPDATE charges SET amount=?,phase='done',data=? WHERE id=?",
                (cost, dump(record), idx),
            )
            if cost > amount:
                db.execute(
                    "INSERT INTO charges(pin,amount,phase) VALUES(?,?,'halted')",
                    (self.pin, MAX_COST),
                )

    def status(self):
        with closing(sqlite3.connect(self.path)) as db:
            return [
                (m, p, n, c / USD)
                for m, p, n, c in db.execute(
                    "SELECT model,phase,count(*),sum(amount) FROM charges GROUP BY model,phase"
                )
            ]


class Rejected(Exception):
    pass


def send(model, payload, key):
    url = urlparse(URLS[RATES[model].provider])
    client = http.client.HTTPSConnection(url.hostname, timeout=90)
    started = time.monotonic()
    try:
        client.request(
            "POST",
            url.path,
            body=payload,
            headers={
                "Authorization": "Bearer " + key,
                "Content-Type": "application/json",
            },
        )
        response = client.getresponse()
        if response.status != 200:
            reason = "HTTP " + str(response.status)
            try:
                problem = json.loads(response.read(65536)).get("error", {})
                for name in ("type", "code", "param"):
                    value = str(problem.get(name, ""))
                    if (
                        re.fullmatch(r"[a-zA-Z0-9_.\[\]-]{1,45}", value)
                        and value not in key
                        and not value.startswith("sk-")
                    ):
                        reason += " " + value
                # Only known, public parameter names are safe to log.
                for field in (
                    "tool_choice",
                    "max_tokens",
                    "reasoning_effort",
                    "reasoning.effort",
                    "parallel_tool_calls",
                    "cursor",
                    "tools[",
                    "enable_thinking",
                    "max_output_tokens",
                    "additionalProperties",
                ):
                    if field in str(problem.get("message", "")):
                        reason += " " + field
            except (ValueError, AttributeError, TypeError):
                pass
            raise Rejected(reason)
        body = json.loads(response.read())
        result = parse(model, body)
        result["ms"] = max(1, round(1000 * (time.monotonic() - started)))
        result["utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        return result
    finally:
        client.close()


def trial(ledger, model, case, key, stop, transport=send):
    answers = []
    while not stop.is_set():
        row, store = simulate(case, answers)
        if row:
            return row
        payload = request_bytes(model, case["task"], store.events)
        idx, record = ledger.begin(model, case["id"], len(answers), payload)
        if idx is not None:
            try:
                record = transport(model, payload, key)
                require(
                    key not in dump(record) or len(key) < 10, "Credential echo rejected"
                )
            except Exception:
                ledger.end(idx, None)
                stop.set()
                raise
            ledger.end(idx, record)
        answers.append(normalize(record["visible"]))


def run(ledger, model, cases, key, workers):
    stop = threading.Event()
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = [pool.submit(trial, ledger, model, c, key, stop) for c in cases]
        for n, job in enumerate(as_completed(jobs), 1):
            try:
                job.result()
            except Exception as e:
                stop.set()
                # Provider text and authentication headers must never enter logs.
                message = (
                    str(e)
                    if isinstance(e, Rejected) or type(e) is ValueError
                    else type(e).__name__
                )
                print(model, "stopped", message[:130], flush=True)
                return False
            if n % 25 == 0 or n == len(jobs):
                print(model, n, "/", len(jobs), flush=True)
    return True


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env", type=Path)
    parser.add_argument(
        "--models",
        choices=list(RATES),
        nargs="+",
        default=list(COHORT),
        help="Defaults to the four published OpenAI and Z.ai models.",
    )
    parser.add_argument("--budget", type=Decimal, default=Decimal("15"))
    parser.add_argument("--execute", choices=["pilot", "all"])
    parser.add_argument("--workers", type=int, choices=range(1, 7), default=3)
    return parser.parse_args(argv)


def main():
    opts = parse_args()
    os.umask(0o077)
    auth = credentials(opts.env)
    ledger = Ledger(DB, int(opts.budget * USD))
    print(
        "Protocol",
        ledger.pin,
        "Providers with keys:",
        sorted(auth),
        "Status",
        ledger.status(),
        flush=True,
    )
    if not opts.execute:
        return
    models = list(dict.fromkeys(opts.models))
    cases = load()
    pilot = [next(c for c in cases if c["id"] == i) for i in PILOT]

    def launch(m):
        key = auth.get(RATES[m].provider)
        if not key:
            print(m, "no API key", flush=True)
            return False
        if not run(ledger, m, pilot, key, 1):
            return False
        if opts.execute == "all":
            return run(ledger, m, cases, key, opts.workers)
        return True

    with ThreadPoolExecutor(max_workers=6) as pool:
        done = list(pool.map(launch, models))
    print("Status", ledger.status(), flush=True)
    if not all(done):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
