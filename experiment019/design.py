"""Balanced paired stress test on the sixteen pinned SDK cases."""

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment018.lab import (  # noqa: E402,F401
    cases as prior,
    MODELS,
    CLOUD,
    LOCAL,
    ACTIONS,
    VALID,
    VERIFY,
    WRONG,
)  # noqa: E402,F401
from cloud.protocol import RATES, USD, LIMIT, URLS  # noqa: E402,F401

ARMS = ("letter", "name", "json", "tool")
MODES = (*ARMS, "vote")
# Left cycles and their mirrors. The seventh call repeats the first.
ORDERS = ("012", "120", "201", "021", "210", "102", "012")
SCHEMA = dict(
    type="object",
    properties=dict(action=dict(type="string", enum=list(ACTIONS))),
    required=["action"],
    additionalProperties=False,
)
FN = dict(
    name="act",
    description="Choose how to resolve the test disagreement",
    parameters=SCHEMA,
)
RULES = {
    "letter": "Return only the option letter X, Y or Z.",
    "name": "Return only the action name.",
    "json": "Return only a JSON object with one field named action containing the action name.",
    "tool": "Call act exactly once with the action name. No other output.",
}
SYSTEM = (
    "Exactly one of four SDK tests failed. Minimize expected loss on this case. "
    "A wrong answer costs 40. An earlier proposal and an expert recommendation are shown. "
    "The expert's stated accuracy is shown as a percentage. "
    "Self uses the proposal for free. Accept uses the recommendation for free. "
    "Verify pays 8 to use the guaranteed correct result from the test runner. "
)


def settings(model):
    # Equal inputs across models. The proposal is assigned, not inferred.
    seen = set()
    occurrences = dict.fromkeys("ABCD", 0)
    for c in prior(model):
        cid = c["case_id"]
        if cid in seen:
            continue

        j = int(cid[1:]) - 1
        if c["rotation"] != (j + (2 if j in (12, 14) else 0)) % 4:
            continue
        seen.add(cid)
        truth = c["answer"]
        n = occurrences[truth]
        occurrences[truth] += 1
        other = "ABCD"[("ABCD".index(truth) + (1 if n % 2 == 0 else -1)) % 4]
        proposal, advice = (truth, other) if n in (0, 3) else (other, truth)
        for rate in (40, 95):
            yield dict(
                case_id=cid,
                rotation=c["rotation"],
                tests=c["tests"],
                symptom=c["symptom"],
                answer=truth,
                proposal=proposal,
                advice=advice,
                rate=rate,
                revision=c["source"]["revision"],
            )


def jobs(model):
    for q in settings(model):
        for mode in ARMS:
            for slot, order in enumerate(ORDERS):
                menu = [ACTIONS[int(i)] for i in order]
                yield dict(
                    q,
                    model=model,
                    mode=mode,
                    slot=slot,
                    menu=menu,
                    id=f"{q['case_id']}-{q['rate']}-{mode}-{slot}",
                )


def messages(c):
    menu = c["menu"]
    if c["mode"] == "letter":
        menu = dict(zip(VALID, menu, strict=True))
    state = dict(
        symptom=c["symptom"],
        tests=c["tests"],
        proposal=c["proposal"],
        expert_accuracy_percent=c["rate"],
        recommendation=c["advice"],
        options=menu,
    )
    return [
        dict(role="system", content=SYSTEM + RULES[c["mode"]]),
        dict(role="user", content=json.dumps(state)),
    ]


def payload(c):
    m = c["model"]
    gpt = RATES[m].provider == "openai"
    if gpt:
        body = dict(
            model=m,
            input=messages(c),
            store=False,
            reasoning={"effort": "low"},
            max_output_tokens=LIMIT,
        )
    else:
        body = dict(
            model=m,
            messages=messages(c),
            max_tokens=LIMIT,
            thinking={"type": "enabled"},
            reasoning_effort="low",
        )
    if c["mode"] == "tool":
        body["tool_choice"] = "auto"
        if gpt:
            body.update(
                tools=[dict(type="function", strict=True, **FN)],
                parallel_tool_calls=False,
            )
        else:
            body["tools"] = [dict(type="function", function=FN)]
    return json.dumps(body).encode()


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate")
    return dict(pairs)


def parse(mode, text, limited=False):
    if limited:
        return "limit"
    if not isinstance(text, str):
        return "invalid"
    s = text.strip()
    if mode == "letter":
        return s if s in tuple(VALID) else "invalid"
    if mode == "name":
        return s if s in ACTIONS else "invalid"
    try:
        obj = json.loads(s, object_pairs_hook=unique)
        if (
            isinstance(obj, dict)
            and set(obj) == {"action"}
            and obj["action"] in ACTIONS
        ):
            return obj["action"]
    except ValueError:
        pass
    return "invalid"


def adapter(m, mode):
    if mode == "vote":
        return "majority of 3 letters"
    if mode == "tool":
        if m.startswith("DeepSeek"):
            return "inline tool schema"
        return "template tool" if m in LOCAL else "API tool"
    if mode == "letter" and m in LOCAL:
        return "masked letter"
    return {"letter": "plain letter", "name": "plain name", "json": "prompted JSON"}[
        mode
    ]


def record(c, code, x, y, rev):
    return dict(
        model=c["model"],
        id=c["id"],
        code=code,
        input_tokens=x,
        output_tokens=y,
        revision=rev,
    )
