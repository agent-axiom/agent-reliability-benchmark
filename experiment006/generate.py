import json
import sys
import http.client
import time
from pathlib import Path
from urllib.parse import urlsplit
from concurrent.futures import ThreadPoolExecutor
from tasks import BANK, LOCAL, CLOUD, task, sha
from cloud.run import Ledger, credentials
from cloud.protocol import USD, RATES, URLS, LIMIT
from bench02.run import Engine


def local(path, msgs):
    engine = Engine(path, 5 if path.name.startswith("gpt") else 8)
    ids = []
    for ms in msgs:
        text = engine.tok.apply_chat_template(
            ms,
            tokenize=False,
            add_generation_prompt=True,
            enable_thinking=False,
            reasoning_effort="low",
        )
        if engine.kind == "harmony":
            text += "<|channel|>final<|message|>"
        if engine.kind == "r1":
            text += "</think>\n\n"
        ids.append(engine.encode(text))
    answers = engine.generate(ids, None, LIMIT, [[i] for i in engine.tok.eos_token_ids])
    return [
        dict(
            source=engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False),
            revision=(path / "revision").read_text().strip(),
            input_tokens=len(x),
            output_tokens=len(a),
        )
        for x, a in zip(ids, answers, strict=True)
    ]


def hosted(m, c, ms, keys, ledger):
    vendor = RATES[m].provider
    url = urlsplit(URLS[vendor])
    g = vendor == "openai"
    req = (
        dict(
            model=m,
            input=ms,
            reasoning={"effort": "low"},
            max_output_tokens=LIMIT,
            store=False,
        )
        if g
        else dict(
            model=m,
            messages=ms,
            max_tokens=LIMIT,
            thinking={"type": "disabled"},
            temperature=0,
        )
    )
    payload = json.dumps(req).encode()
    for attempt in range(3):
        idx, row = ledger.begin(m, c["id"], 0, payload)
        if idx is None:
            return row
        conn = http.client.HTTPSConnection(url.hostname, timeout=100)
        try:
            conn.request(
                "POST",
                url.path,
                payload,
                {
                    "Content-Type": "application/json",
                    "Authorization": "Bearer " + keys[vendor],
                },
            )
            res = conn.getresponse()
            raw = res.read()
            if res.status != 200:
                raise RuntimeError(f"HTTP {res.status}")
            d = json.loads(raw)
            u = d["usage"]
            if g:
                text = "".join(
                    part["text"]
                    for item in d["output"]
                    if item["type"] == "message"
                    for part in item["content"]
                    if part["type"] == "output_text"
                )
            else:
                text = d["choices"][0]["message"].get("content") or ""
            row = dict(
                source=text,
                revision=d["model"],
                input_tokens=u["input_tokens" if g else "prompt_tokens"],
                output_tokens=u["output_tokens" if g else "completion_tokens"],
            )
        except Exception as e:
            ledger.end(idx, None)
            if (
                attempt == 2
                or isinstance(e, RuntimeError)
                and str(e) not in ("HTTP 429", "HTTP 502", "HTTP 503", "HTTP 504")
            ):
                raise
            time.sleep(4 * (attempt + 1))
            continue
        finally:
            conn.close()
        ledger.end(idx, row)
        return row


if __name__ == "__main__":
    mode, repo, out, arg = sys.argv[1:]
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    msgs = [task(repo, c) for c in BANK]

    def save(m, rows):
        with (out / (m + ".jsonl")).open("x") as f:
            for c, ms, r in zip(BANK, msgs, rows, strict=True):
                print(
                    json.dumps(
                        dict(
                            model=m, id=c["id"], prompt_sha256=sha(json.dumps(ms)), **r
                        )
                    ),
                    file=f,
                )
        print(m, len(rows), flush=True)

    if mode == "local":
        m = Path(arg).name
        assert m in LOCAL
        save(m, local(Path(arg), msgs))
    elif mode == "cloud":
        ledger = Ledger(out / "budget.sqlite", 5 * USD)
        keys = credentials(Path(arg))

        def collect(m):
            if (out / (m + ".jsonl")).exists():
                return
            with ThreadPoolExecutor(2) as pool:
                rows = list(
                    pool.map(lambda c, ms: hosted(m, c, ms, keys, ledger), BANK, msgs)
                )
            save(m, rows)
            print(ledger.status(), flush=True)

        with ThreadPoolExecutor(4) as pool:
            list(pool.map(collect, CLOUD))
