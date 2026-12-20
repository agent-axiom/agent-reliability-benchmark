"""Frozen native function-call adapters for the six hosted checkpoints."""

from dataclasses import dataclass
import hashlib
import json
import re
from pathlib import Path

from bench02.protocol import dump, instructions, pairs, tools, decode

ROOT = Path(__file__).resolve().parents[1]
VERSION = "0.2.1"
LIMIT = 768
URLS = {
    "openai": "https://api.openai.com/v1/responses",
    "zai": "https://api.z.ai/api/paas/v4/chat/completions",
    "qwen": "https://ap-southeast-1.maas.qwencloudapi.com/compatible-mode/v1/chat/completions",
}
KEYS = {"openai": "OPENAI_API_KEY", "zai": "ZAI_API_KEY", "qwen": "DASHSCOPE_API_KEY"}


@dataclass(frozen=True)
class Rate:
    provider: str
    # USD per 1M tokens in cents. Integer cost unit is 1e-8 USD.
    input: int
    output: int

    def price(self, prompt, completion):
        return prompt * self.input + completion * self.output


USD = 100_000_000
RATES = {
    "gpt-6-luna": Rate("openai", 10, 50),
    "gpt-6.2-sol": Rate("openai", 200, 1000),
    "glm-5.3-flash": Rate("zai", 15, 50),
    "glm-5.3": Rate("zai", 140, 440),
    "qwen3.5-flash": Rate("qwen", 10, 40),
    "qwen3.6-plus": Rate("qwen", 50, 300),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def protocol_id():
    files = [
        "cloud/protocol.py",
        "bench02/protocol.py",
        "bench02/store.py",
        "bench02/core.py",
        "bench02/suite.json",
        "bench02/anvil.py",
        "bench02/adapter.py",
    ]
    return sha(dump({f: sha((ROOT / f).read_bytes()) for f in files}).encode())


def request(model, task, events):
    """Build from visible observations only, never from the scenario or expected path."""
    provider = RATES[model].provider
    op = task["operation"]
    system = instructions(op)
    functions = tools(op)
    turns = [dict(role="user", content=dump(task))]
    for i, event in enumerate(events):
        call_id = f"call_{i:08}"
        name = event["action"]["name"]
        arguments = dump(event["action"]["arguments"])
        result = dump(event["result"])
        if provider == "openai":
            turns.extend(
                [
                    dict(
                        type="function_call",
                        call_id=call_id,
                        name=name,
                        arguments=arguments,
                    ),
                    dict(type="function_call_output", call_id=call_id, output=result),
                ]
            )
        else:
            fn = dict(name=name, arguments=arguments)
            turns.extend(
                [
                    dict(
                        role="assistant",
                        content="",
                        tool_calls=[dict(id=call_id, type="function", function=fn)],
                    ),
                    dict(role="tool", tool_call_id=call_id, content=result),
                ]
            )
    if provider == "openai":
        return dict(
            model=model,
            input=turns,
            instructions=system,
            store=False,
            tools=[
                dict(type="function", strict=False, **t["function"]) for t in functions
            ],
            reasoning=dict(effort="low"),
            parallel_tool_calls=False,
            max_output_tokens=LIMIT,
            tool_choice="auto",
        )
    extra = (
        dict(thinking=dict(type="enabled"), reasoning_effort="low")
        if provider == "zai"
        else dict(enable_thinking=False, parallel_tool_calls=False)
    )
    return dict(
        model=model,
        messages=[dict(role="system", content=system), *turns],
        tools=functions,
        tool_choice="auto",
        max_tokens=LIMIT,
        **extra,
    )


def request_bytes(model, task, events):
    return dump(request(model, task, events)).encode()


def reserve(model, payload):
    require(len(payload) <= 32000, "Unexpected request size")
    return RATES[model].price(len(payload) + 4096, LIMIT)


def counter(value):
    require(type(value) is int and value >= 0, "Missing or invalid token count")
    return value


def identity(model, served):
    require(
        isinstance(served, str)
        and re.fullmatch(re.escape(model) + r"(?:-\d{4}-\d\d-\d\d)?", served, re.I),
        "Unexpected model ID",
    )


def parse(model, response):
    """Keep only visible output. Never serialize auth, request IDs or hidden reasoning."""
    served = response["model"]
    identity(model, served)
    usage = response["usage"]
    oa = RATES[model].provider == "openai"
    inp = "input_tokens" if oa else "prompt_tokens"
    out = "output_tokens" if oa else "completion_tokens"
    ni, no = counter(usage[inp]), counter(usage[out])
    require(
        ni > 0 and counter(usage["total_tokens"]) == ni + no and no <= LIMIT,
        "Invalid API usage",
    )
    cached = counter((usage.get(inp + "_details") or {}).get("cached_tokens", 0))
    require(cached <= ni, "Invalid cache usage")
    calls = []
    text = []
    if oa:
        require(response["status"] in ("completed", "incomplete"), "Provider failure")
        limited = response["status"] == "incomplete"
        if limited:
            require(
                (response.get("incomplete_details") or {}).get("reason")
                == "max_output_tokens",
                "Unscorable interruption",
            )
        for item in response["output"]:
            if item["type"] == "function_call":
                calls.append([item["name"], item["arguments"]])
            elif item["type"] == "message":
                text.extend(
                    c["text"] for c in item["content"] if c["type"] == "output_text"
                )
            else:
                require(item["type"] == "reasoning", "Unexpected output type")
    else:
        require(len(response["choices"]) == 1, "Expected one choice")
        choice = response["choices"][0]
        require(
            choice["finish_reason"] in ("stop", "tool_calls", "length"),
            "Unscorable interruption",
        )
        limited = choice["finish_reason"] == "length"
        msg = choice["message"]
        text = [msg.get("content") or ""]
        for call in msg.get("tool_calls") or []:
            require(call["type"] == "function", "Unexpected call type")
            fn = call["function"]
            calls.append([fn["name"], fn["arguments"]])
    visible = dict(calls=calls, text="".join(text).strip(), limited=limited)
    return dict(
        served=served,
        input_tokens=ni,
        output_tokens=no,
        cached_tokens=cached,
        visible=visible,
    )


def normalize(visible):
    calls, text = visible["calls"], visible["text"]
    if visible["limited"] or len(calls) > 1 or (calls and text):
        return ""
    if not calls:
        # Only terminal answers may come through plain text.
        return text if isinstance(decode(text), str) else ""
    name, args = calls[0]
    try:
        if isinstance(args, str):
            args = json.loads(args, object_pairs_hook=pairs)
        if not isinstance(args, dict):
            return ""
        return dump(dict(name=name, arguments=args))
    except (ValueError, TypeError, RecursionError):
        return ""
