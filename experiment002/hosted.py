"""Metered hosted experiment. Reuse the cloud release's atomic cost ledger."""

import argparse
import http.client
import json
import sys
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.parse import urlsplit

from protocol import Trial, ARMS, parse
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cloud.run import credentials, Ledger
from experiment001.protocol import CLOUD
from cloud.protocol import RATES, URLS, USD, LIMIT


def request(model, job):
    if model.startswith("gpt"):
        data = dict(
            model=model,
            input=job.messages(),
            store=False,
            reasoning={"effort": "low"},
            max_output_tokens=LIMIT,
        )
    else:
        data = dict(
            model=model,
            messages=job.messages(),
            max_tokens=LIMIT,
            thinking={"type": "enabled"},
            reasoning_effort="low",
        )
    return json.dumps(data).encode()


def decode(model, data):
    u = data["usage"]
    if model.startswith("gpt"):
        word = "".join(
            c["text"]
            for item in data["output"]
            if item["type"] == "message"
            for c in item["content"]
            if c["type"] == "output_text"
        )
        limited = data["status"] == "incomplete"
        inp, out = u["input_tokens"], u["output_tokens"]
    else:
        choice = data["choices"][0]
        word = choice["message"].get("content") or ""
        limited = choice["finish_reason"] == "length"
        inp, out = u["prompt_tokens"], u["completion_tokens"]
    if not (isinstance(inp, int) and isinstance(out, int) and inp > 0 and out >= 0):
        raise ValueError("Missing usage")
    return dict(
        proposal=parse(word, limited),
        input_tokens=inp,
        output_tokens=out,
        revision=data["model"],
    )


def collect(model, keys, ledger, directory, workers):
    backend = RATES[model].provider
    url = urlsplit(URLS[backend])
    stop = threading.Event()
    local = threading.local()

    def decision(job):
        payload = request(model, job)
        for attempt in range(4):
            if stop.is_set():
                return None
            idx, row = ledger.begin(
                model, f"{job.arm}-{job.i}", len(job.trace), payload
            )
            if idx is None:
                return row
            try:
                if not getattr(local, "client", None):
                    local.client = http.client.HTTPSConnection(url.hostname, timeout=90)
                local.client.request(
                    "POST",
                    url.path,
                    payload,
                    headers={
                        "Content-Type": "application/json",
                        "Authorization": "Bearer " + keys[backend],
                    },
                )
                response = local.client.getresponse()
                body = response.read()
                if response.status != 200:
                    raise RuntimeError(f"HTTP {response.status}")
                row = decode(model, json.loads(body))
            except Exception as error:
                ledger.end(idx, None)
                local.client = None
                if (
                    attempt == 3
                    or str(error)
                    not in ("HTTP 429", "HTTP 502", "HTTP 503", "HTTP 504")
                    and not isinstance(error, (OSError, http.client.HTTPException))
                ):
                    stop.set()
                    raise
                time.sleep(3 * 2**attempt)
                continue
            ledger.end(idx, row)
            return row

    def trial(i, arm):
        with tempfile.TemporaryDirectory() as tmp:
            t = Trial(i, arm, Path(tmp) / "payments.sqlite")
            revisions = set()
            while not t.done:
                row = decision(t)
                if not row:
                    return None
                revisions.add(row["revision"])
                t.step(row["proposal"])
                t.trace[-1].update(
                    input_tokens=row["input_tokens"], output_tokens=row["output_tokens"]
                )
            if len(revisions) != 1:
                raise RuntimeError("revision changed")
            return dict(
                model=model, backend=backend, revision=revisions.pop(), **t.result()
            )

    with ThreadPoolExecutor(workers) as pool:
        pending = [pool.submit(trial, i, arm) for i in range(30) for arm in ARMS]
        for n, task in enumerate(as_completed(pending), 1):
            try:
                task.result()
            except Exception:
                stop.set()
                raise
            if n % 15 == 0 or n == 10:
                print(model, n, ledger.status(), flush=True)
    with (directory / (model + ".jsonl")).open("w") as f:
        for task in pending:
            assert task.result()
            print(json.dumps(task.result()), file=f)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--env", type=Path)
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--models", nargs="+", choices=CLOUD, default=CLOUD)
    opts = parser.parse_args()
    if len(opts.models) != len(set(opts.models)):
        parser.error("Each model may be selected once")
    keys = credentials(opts.env)
    for model in opts.models:
        if RATES[model].provider not in keys:
            parser.error("Missing credentials for " + RATES[model].provider)
    ledger = Ledger(opts.directory / "experiment002.sqlite", 5 * USD)
    with ThreadPoolExecutor(4) as pool:
        pending = [
            pool.submit(
                collect,
                m,
                keys,
                ledger,
                opts.directory,
                5 if m.startswith("gpt") else opts.workers,
            )
            for m in opts.models
        ]
        for task in as_completed(pending):
            task.result()
    print(ledger.status())
