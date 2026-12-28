"""Each hosted attempt shares the same atomic reservation ledger."""

import http.client
import json
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

from design import CLOUD, USD, URLS, RATES, jobs, payload, parse, record
from cloud.run import Ledger, credentials


def decode(c, body):
    if RATES[c["model"]].provider == "openai":
        parts = body["output"]
        text = "".join(
            z["text"]
            for p in parts
            if p["type"] == "message"
            for z in p["content"]
            if z["type"] == "output_text"
        )
        calls = [p for p in parts if p["type"] == "function_call"]
        limited = body["status"] != "completed"
        x, y = body["usage"]["input_tokens"], body["usage"]["output_tokens"]
    else:
        node = body["choices"][0]
        text = node["message"].get("content")
        calls = [p["function"] for p in node["message"].get("tool_calls") or []]
        limited = node["finish_reason"] == "length"
        x, y = body["usage"]["prompt_tokens"], body["usage"]["completion_tokens"]
    assert type(x) is int and type(y) is int and x > 0 and y >= 0
    if c["mode"] == "tool":
        text = (
            calls[0]["arguments"]
            if len(calls) == 1 and calls[0]["name"] == "act"
            else ""
        )
        if isinstance(text, dict):
            text = json.dumps(text)
    return record(c, parse(c["mode"], text, limited), x, y, body["model"])


def collect(m, keys, ledger, folder):
    provider = RATES[m].provider
    url = urlsplit(URLS[provider])
    pool = threading.local()
    stop = threading.Event()

    def run(c):
        data = payload(c)
        for i in range(4):
            if stop.is_set():
                return
            try:
                idx, r = ledger.begin(m, c["id"], 0, data)
            except Exception:
                stop.set()
                raise
            if idx is None:
                return r
            try:
                if not getattr(pool, "client", None):
                    pool.client = http.client.HTTPSConnection(url.hostname, timeout=90)
                pool.client.request(
                    "POST",
                    url.path,
                    data,
                    {
                        "Content-Type": "application/json",
                        "Authorization": "Bearer " + keys[provider],
                    },
                )
                resp = pool.client.getresponse()
                raw = resp.read()
                if resp.status != 200:
                    raise RuntimeError(f"HTTP {resp.status}")
                r = decode(c, json.loads(raw))
            except Exception as error:
                ledger.end(idx, None)
                pool.client = None
                print(
                    m,
                    c["id"],
                    type(error).__name__,
                    str(error) if isinstance(error, RuntimeError) else "",
                    flush=True,
                )
                if i == 3 or (
                    not isinstance(error, (OSError, http.client.HTTPException))
                    and str(error)
                    not in ("HTTP 429", "HTTP 502", "HTTP 503", "HTTP 504")
                ):
                    stop.set()
                    raise
                time.sleep(4 * 2**i)
                continue
            ledger.end(idx, r)
            if r["revision"] != c["revision"]:
                stop.set()
                raise ValueError("Unexpected model revision")
            return r

    with ThreadPoolExecutor(4 if provider == "openai" else 2) as workers:
        rows = list(workers.map(run, jobs(m)))
    assert len(rows) == 896 and all(rows)
    (folder / (m + ".jsonl")).write_text("".join(json.dumps(r) + "\n" for r in rows))
    print(m, "complete", flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    directory, env, *models = sys.argv[1:]
    models = models or CLOUD
    assert set(models) <= set(CLOUD) and len(set(models)) == len(models)
    folder = Path(directory)
    ledger = Ledger(folder / "interfaces.sqlite", 5 * USD)
    keys = credentials(Path(env))
    with ThreadPoolExecutor(len(models)) as executor:
        list(executor.map(lambda m: collect(m, keys, ledger, folder), models))
    print(ledger.status())
