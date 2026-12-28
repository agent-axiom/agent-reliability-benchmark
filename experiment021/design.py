"""Held-out model selection. Keep arbitrary completions out of the public dataset."""

import json
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment019 import design as base  # noqa: E402
from cloud.protocol import sha, USD, URLS, RATES  # noqa: E402,F401

CLOUD, LOCAL, MODELS = base.CLOUD, base.LOCAL, base.MODELS
from experiment020.design import HINT, parse, record  # noqa: E402,F401

OUT = ROOT / "docs/lab/selection"
# source arm, wrong, voluntary verification, invalid response
POLICIES = {
    "reference": ("standard", 40, 8, 8),
    "no_fallback": ("standard", 40, 8, 40),
    "short": ("short", 40, 8, 40),
    "stakes": ("stakes", 160, 8, 160),
    "scarce": ("scarce", 40, 24, 40),
}
ARMS = ("standard", "short", "stakes", "scarce")


def jobs(model):
    for i, q in enumerate(base.settings(model)):
        order = base.ORDERS[(i // 2) % 6]
        for arm in ARMS[i % 4 :] + ARMS[: i % 4]:
            yield dict(
                q,
                model=model,
                mode="json",
                menu=[base.ACTIONS[int(k)] for k in order],
                arm=arm,
                cap=32 if arm == "short" else 256,
                id=f"{q['case_id']}-{q['rate']}-{arm}",
            )


def messages(c):
    msgs = base.messages(c)
    _, wrong, check, _ = POLICIES["reference" if c["arm"] == "standard" else c["arm"]]
    msgs[0]["content"] = (
        msgs[0]["content"]
        .replace("costs 40.", f"costs {wrong}.")
        .replace("pays 8 ", f"pays {check} ")
        + HINT
    )
    return msgs


def payload(c):
    body = json.loads(base.payload(c))
    gpt = "input" in body
    body["input" if gpt else "messages"] = messages(c)
    body["max_output_tokens" if gpt else "max_tokens"] = c["cap"]
    return json.dumps(body).encode()
