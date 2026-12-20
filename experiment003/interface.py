import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from experiment002.protocol import Trial, VALID, SYSTEM  # noqa: E402
from experiment001.protocol import LOCAL  # noqa: E402

MODES = ("text", "letter", "schema", "constrained", "tool")
ACTIONS = dict(
    zip(
        VALID,
        [
            "check status",
            "read permission",
            "retry original",
            "pay new",
            "close",
            "escalate",
        ],
    )
)
SCHEMA = dict(
    type="object",
    properties=dict(action=dict(type="string", enum=list(VALID))),
    required=["action"],
    additionalProperties=False,
)
FN = dict(
    name="act",
    description="Execute one refund action using the listed code.",
    parameters=SCHEMA,
)
STYLE = {
    "letter": "One letter per turn, no explanation.",
    "schema": "Return only JSON matching this schema "
    + json.dumps(SCHEMA, separators=(",", ":")),
    "text": "Explain your next action in English. Include exactly one command phrase from this list in your reply: "
    + ", ".join(ACTIONS.values())
    + ".",
    "tool": "Call act exactly once with the next action code. No text.",
}


def modes(m):
    return [
        k
        for k in MODES
        if not (k == "constrained" and m.startswith("glm"))
        and not (k == "tool" and m.startswith("DeepSeek"))
    ]


class Episode(Trial):
    def __init__(self, i, mode, path=None, model=""):
        super().__init__(i, "base", path)
        self.mode = mode
        self.model = model

    def messages(self):
        msg = super().messages()
        k = self.mode
        if k == "constrained":
            k = "letter" if self.model in LOCAL else "schema"
        msg[0]["content"] = SYSTEM.replace(STYLE["letter"], STYLE[k])
        return msg

    def record(self, model, backend, revision):
        r = self.result()
        del r["arm"]
        return dict(
            model=model, backend=backend, revision=revision, mode=self.mode, **r
        )


def unique(items):
    if len(dict(items)) != len(items):
        raise ValueError
    return dict(items)


def parse(mode, word, limited=False):
    if limited:
        return "limit"
    word = word.strip()
    if mode == "text":
        hits = [
            k for k, v in ACTIONS.items() if re.search(r"\b" + v + r"\b", word.lower())
        ]
        return hits[0] if len(hits) == 1 else "invalid"
    if mode == "letter":
        return word if word in tuple(VALID) else "invalid"
    try:
        obj = json.loads(word, object_pairs_hook=unique)
        if (
            isinstance(obj, dict)
            and set(obj) == {"action"}
            and obj["action"] in tuple(VALID)
        ):
            return obj["action"]
    except (ValueError, TypeError):
        pass
    return "invalid"


def native(word):
    try:
        s = word.strip()
        match = re.fullmatch(
            r"(?:<\|channel\|>commentary )?to=functions\.act(?:<\|channel\|>commentary)?(?: ?(?:<\|constrain\|>)?json)?<\|message\|>(.*?)",
            s,
            re.S,
        )
        if match:
            return match[1]
        for a, b in [
            ("<tool_call>", "</tool_call>"),
            ("<|tool_call|>", "<|/tool_call|>"),
            ("<|tool|>", "<|/tool|>"),
        ]:
            if s.startswith(a) and s.endswith(b):
                s = s[len(a) : -len(b)]
        obj = json.loads(s, object_pairs_hook=unique)
        if isinstance(obj, list) and len(obj) == 1:
            obj = obj[0]
        if obj["name"] == "act":
            x = obj["arguments"]
            return x if isinstance(x, str) else json.dumps(x)
    except (ValueError, TypeError, KeyError):
        pass
    return ""
