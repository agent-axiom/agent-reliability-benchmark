"""Run one locked sample panel. Explicit model and cloud opt-in required."""
import argparse
import json
import os
import sys
from pathlib import Path
from urllib.request import Request, build_opener

import arb
import llm

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from cloud.cohort import COHORT
from cloud.protocol import KEYS, URLS, RATES

LOCAL = ("Qwen2.5-3B-Instruct-4bit", "Qwen3-4B-Instruct-2507-4bit",
         "Qwen3-1.7B-4bit", "Phi-4-mini-instruct-4bit",
         "DeepSeek-R1-Distill-Qwen-7B-4bit", "gpt-oss-20b-MXFP4-Q4")


def run(model, cloud):
    if cloud != (model in COHORT):
        raise ValueError("Hosted models require --cloud, local models forbid it")
    provider = RATES[model].provider if cloud else "mlx"
    if not cloud and Path(os.environ["ARB_MODEL"]).name != model:
        raise ValueError("Local checkpoint path must end in the selected model name")
    headers = {"Content-Type": "application/json"}
    if cloud:
        headers["Authorization"] = "Bearer " + os.environ[KEYS[provider]]
    usage = []

    def policy(event):
        messages = llm.messages(event)
        if provider == "openai":
            body = dict(model=model, input=messages, store=False,
                        reasoning={"effort": "low"}, max_output_tokens=768)
        else:
            body = dict(model=model if cloud else os.environ["ARB_MODEL"],
                        messages=messages, max_tokens=768)
            if cloud:
                body.update(thinking={"type": "enabled"}, reasoning_effort="low")
            else:
                body.update(temperature=0)
        url = URLS.get(provider, "http://127.0.0.1:19174/v1/chat/completions")
        req = Request(url, json.dumps(body).encode(), headers)
        with build_opener(llm.NoRedirect()).open(req, timeout=150) as response:
            data = json.load(response)
        meter = data.get("usage") or {}
        usage.append([meter.get("input_tokens", meter.get("prompt_tokens")),
                      meter.get("output_tokens", meter.get("completion_tokens"))])
        if provider == "openai":
            text = "".join(c["text"] for item in data["output"] if item["type"] == "message"
                           for c in item["content"] if c["type"] == "output_text")
            limited = data["status"] == "incomplete"
        else:
            choice = data["choices"][0]
            text = choice["message"].get("content") or ""
            limited = choice["finish_reason"] == "length"
        if limited:
            return "limit"
        text = llm.visible_action(text, model)
        if text.startswith('"'):
            try:
                text = json.loads(text)
            except ValueError:
                return "invalid"
        return text if text in ("check", "retry", "retry_new", "stop", "escalate") else "invalid"

    rows = []
    for name in arb.CASES:
        row = arb.simulate(name, policy=policy)
        print(model, name, row["traces"], flush=True)
        rows.append(dict(model=model, backend=provider, usage=usage.copy(), **row))
        usage.clear()
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("model", choices=LOCAL + COHORT)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cloud", action="store_true")
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists")
    rows = run(args.model, args.cloud)
    with args.output.open("x") as f:
        for result in rows:
            print(json.dumps(result), file=f)
