"""Paired benchmark audit. Keep arbitrary completions out of the public dataset."""

import json
import sys
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment019 import design as base  # noqa: E402
from cloud.protocol import sha, USD, URLS, RATES  # noqa: E402,F401

CLOUD, LOCAL, MODELS = base.CLOUD, base.LOCAL, base.MODELS
ARMS = ("plain256", "hint256", "plain32", "hint32", "repeat")
HINT = ' Output shape: {"action":"<action name>"}. Replace the placeholder.'
OUT = ROOT / "docs/lab/trust"


def jobs(model):
    for i, q in enumerate(base.settings(model)):
        order = base.ORDERS[(i // 2) % 6]
        for arm in ARMS[i % 5 :] + ARMS[: i % 5]:
            yield dict(
                q,
                model=model,
                mode="json",
                menu=[base.ACTIONS[int(k)] for k in order],
                arm=arm,
                cap=32 if arm.endswith("32") else 256,
                id=f"{q['case_id']}-{q['rate']}-{arm}",
            )


def messages(c):
    msgs = base.messages(c)
    if c["arm"].startswith("hint"):
        msgs[0]["content"] += HINT
    return msgs


def payload(c):
    body = json.loads(base.payload(c))
    gpt = "input" in body
    body["input" if gpt else "messages"] = messages(c)
    body["max_output_tokens" if gpt else "max_tokens"] = c["cap"]
    return json.dumps(body).encode()


def parse(text, compatible):
    s = text.strip()
    if compatible:
        if s in base.ACTIONS:
            return s
        fence = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```", s, re.S)
        if fence:
            s = fence[1]
    return base.parse("json", s)


def record(c, text, limited, x, y, rev):
    text = text or ""
    assert (
        isinstance(text, str)
        and type(x) is int
        and x > 0
        and type(y) is int
        and 0 <= y
        and (y <= c["cap"] or (limited and c["model"] in CLOUD))
    )
    ok = not limited and parse(text, True) in base.ACTIONS
    return dict(
        model=c["model"],
        id=c["id"],
        revision=rev,
        input_tokens=x,
        output_tokens=y,
        status="limit" if limited else "candidate" if ok else "other",
        output=text if ok else "",
        digest=sha(text.encode()),
    )
