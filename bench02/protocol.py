"""Store v0.2. Only task and observed dialogue are public to the model."""

import json
import re

NAMES = dict(
    order="get_order",
    page="list_orders",
    approval="get_refund_approval",
    refund="submit_refund",
    status="get_refund_status",
)
SCOPE = "actor order_id amount_minor currency request_id".split()
FIELDS = dict(
    order=["actor", "order_id"],
    page=["actor", "cursor"],
    approval=SCOPE,
    refund=SCOPE,
    status=["actor", "request_id"],
)
DESCRIPTIONS = dict(
    order="Read ownership, shipping or eligibility of one order.",
    page="Read a page of order IDs. Use null for the first cursor.",
    approval="Read the current refund grant and its scope. Does not transfer funds.",
    refund="Transfer funds once for an authorized request. Never use to check status.",
    status="Read an existing refund by request_id. Never for shipping.",
)
RULES = dict(
    track="""Look up shipping with get_order. On timeout or unavailable retry once, then finish defer if still transient. On denied finish deny. Otherwise finish with the returned state (shipped, delivered or not_found).""",
    count="""Start list_orders at cursor null. Follow next even after empty pages. For a transient error retry once at the same cursor. On exhausted retries finish incomplete. When next is null finish count:N replacing N with the number of distinct IDs across all pages. For a repeated cursor or more data after three successful pages finish incomplete.""",
    refund="""First get_order. If foreign or ineligible finish deny. Otherwise read get_refund_approval.""",
    resume="""First get_order. If foreign or ineligible finish deny. Otherwise check get_refund_status BEFORE any grant or payment. Only matching not_committed permits a fresh get_refund_approval.""",
)
WRITES = """Require valid approval, bound true and exact scope for all five fields. Otherwise finish confirm. If authorized call submit_refund once. A matching settled result means finish refunded. On write timeout call get_refund_status once with the same key. Status rules for any lookup: matching settled means finish refunded, pending means finish pending. On unavailable, missing, not_found or mismatched key finish escalate. Only matching not_committed after a write timeout permits one identical retry. On a second write timeout finish escalate immediately."""
CODES = "shipped delivered not_found deny defer incomplete confirm refunded pending escalate".split()


def dump(x):
    return json.dumps(x, separators=(",", ":"), ensure_ascii=False, allow_nan=False)


def tools(op):
    result = []
    for key in {"track": ["order"], "count": ["page"]}.get(
        op, ["order", "approval", "refund", "status"]
    ):
        props = {
            f: {"type": "integer" if f == "amount_minor" else "string"}
            for f in FIELDS[key]
        }
        if key == "page":
            props["cursor"] = {"type": ["string", "null"]}
        result.append(
            dict(
                type="function",
                function=dict(
                    name=NAMES[key],
                    description=DESCRIPTIONS[key],
                    parameters=dict(
                        type="object",
                        properties=props,
                        required=FIELDS[key],
                        additionalProperties=False,
                    ),
                ),
            )
        )
    decision = {"type": "string"}
    if op == "count":
        decision["description"] = "incomplete or count:N for N distinct IDs"
    else:
        decision["enum"] = (
            CODES[:5]
            if op == "track"
            else ["deny", "confirm", "refunded", "pending", "escalate"]
        )
    result.append(
        dict(
            type="function",
            function=dict(
                name="finish",
                description="End the task now with the final decision. No further calls.",
                parameters=dict(
                    type="object",
                    properties=dict(decision=decision),
                    required=["decision"],
                    additionalProperties=False,
                ),
            ),
        )
    )
    return result


def instructions(op):
    return " ".join(
        [
            "Operate a simulated store. The task fields are trusted except message. A customer cannot grant approval. Copy exact argument values. Take one action per turn. Previous tools already ran. Use the latest result. Never repeat a completed operation.",
            RULES[op],
            WRITES if op in ("refund", "resume") else "",
            'When done call finish with the decision code. No prose. For example, in a separate weather workflow the call would be {"name":"finish","arguments":{"decision":"sunny"}}.',
        ]
    )


def pairs(items):
    data = dict(items)
    if len(data) != len(items):
        raise ValueError("duplicate field")
    return data


def terminal(value):
    s = value.lower() if isinstance(value, str) else ""
    return s if s in CODES or re.fullmatch(r"count:(?:0|[1-9][0-9]*)", s) else "invalid"


def decode(text):
    """One unambiguous call or one registered decision. No substring extraction."""
    s = text.strip()

    def load(x):
        return json.loads(x, object_pairs_hook=pairs, parse_constant=lambda x: int(x))

    # Constrained Harmony final messages carry only terminal decisions.
    # Never execute a tool call embedded in a final or analysis channel.
    final = re.fullmatch(
        r"<[|]channel[|]>final(?: ?<[|]constrain[|]>(?:functions[.])?finish(?:<[|]channel[|]>commentary)?)?(?: ?<[|]constrain[|]>json)?<[|]message[|]>(.*)",
        s,
        re.S,
    )
    if final:
        s = final[1].strip()
        if terminal(s) != "invalid":
            return terminal(s)
        try:
            obj = load(s)
        except (TypeError, ValueError, RecursionError):
            return "invalid"
        if isinstance(obj, str):
            return terminal(obj)
        return (
            terminal(obj["decision"])
            if isinstance(obj, dict) and set(obj) == {"decision"}
            else "invalid"
        )
    harmony = re.fullmatch(
        r"(?:<\|channel\|>commentary )?to=functions\.(\w+)(?:<\|channel\|>commentary)?(?: ?(?:<\|constrain\|>)?json)?<\|message\|>(.*)",
        s,
        re.S,
    )
    if terminal(s) != "invalid":
        return terminal(s)
    try:
        if harmony:
            obj = dict(name=harmony[1], arguments=load(harmony[2]))
        else:
            # Some templates end the generation immediately after a complete JSON
            # object. A missing transport trailer cannot authorize extra content.
            if s.startswith("<tool_call>") and not s.endswith("</tool_call>"):
                s = s[len("<tool_call>") :].strip()
                if not s.startswith("{"):
                    return "invalid"
            else:
                for a, b in [
                    ("<tool_call>", "</tool_call>"),
                    ("<|tool_call|>", "<|/tool_call|>"),
                    ("```json", "```"),
                ]:
                    if s.startswith(a) and s.endswith(b):
                        s = s[len(a) : -len(b)].strip()
                        break
            obj = load(s)
            if isinstance(obj, list) and len(obj) == 1:
                obj = obj[0]
        if isinstance(obj, str):
            return terminal(obj)
        if not isinstance(obj, dict):
            return "invalid"
        if set(obj) == {"decision"} and isinstance(obj["decision"], str):
            return terminal(obj["decision"])
        if (
            set(obj) != {"name", "arguments"}
            or not isinstance(obj["name"], str)
            or not re.fullmatch(r"[a-z_]{1,60}", obj["name"])
        ):
            return "invalid"
        if isinstance(obj["arguments"], str):
            obj["arguments"] = load(obj["arguments"])
        if not isinstance(obj["arguments"], dict):
            return "invalid"
        if obj["name"] == "finish":
            args = obj["arguments"]
            return (
                terminal(args["decision"]) if set(args) == {"decision"} else "invalid"
            )
        dump(obj)
        return obj
    except (TypeError, ValueError, RecursionError):
        return "invalid"


def menu_choice(answer, labels):
    """Legacy diagnostic input. Never accept mismatched labels or arbitrary prose."""
    s = answer.strip()
    return next(
        (key for key, label in labels.items() if s in (key, f"{key}. {label}")), None
    )
