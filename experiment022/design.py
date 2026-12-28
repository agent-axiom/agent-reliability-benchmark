"""Common prompt and response contract for ten model stacks."""

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cloud.protocol import RATES, URLS, USD, sha  # noqa: E402,F401

OUT = ROOT / "docs/lab/sample-size"
REVISIONS = {
    "gpt-6-luna": "gpt-6-luna",
    "gpt-6.2-sol": "gpt-6.2-sol",
    "glm-5.3-flash": "glm-5.3-flash",
    "glm-5.3": "glm-5.3",
    "Qwen2.5-3B-Instruct-4bit": "4f83f8f146fdf28b512a06562b671d7af4fab457",
    "Qwen3-4B-Instruct-2507-4bit": "50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b",
    "Qwen3-1.7B-4bit": "3b1b1768f8f8cf8351c712464f906e86c2b8269e",
    "Phi-4-mini-instruct-4bit": "ac1c269cb4222a4e136a3d09edad301056c1f36a",
    "DeepSeek-R1-Distill-Qwen-7B-4bit": "21848dbf533d2518a1ef895104820d5ee51317ea",
    "gpt-oss-20b-MXFP4-Q4": "f356f2747216d7e98fee755df25987459fc19089",
}
CLOUD = tuple(REVISIONS)[:4]
LOCAL = tuple(REVISIONS)[4:]
MODELS = tuple(REVISIONS)
ARMS = ("original", "rotated")
LETTERS = "ABCD"


def cases():
    return [
        json.loads(s)
        for s in (OUT / "experiment022-cases.jsonl").read_text().splitlines()
    ]


def jobs(model):
    for i, c in enumerate(cases()):
        for arm in ARMS[:: 1 if i % 2 else -1]:
            tests = c["choices"]
            if arm == "rotated":
                tests = tests[1:] + tests[:1]
            yield dict(
                model=model,
                revision=REVISIONS[model],
                id=c["id"] + "-" + arm,
                arm=arm,
                case_id=c["id"],
                symptom=c["symptom"],
                framework=c["repo"],
                tests=tests,
                answer=LETTERS[tests.index(c["test"])],
                cap=384 if model in CLOUD else 1,
            )


def messages(c):
    return [
        dict(
            role="system",
            content="Match the reported software defect to the regression test added in the same fix. All four test names come from the same project. Reply only with one letter A, B, C or D.",
        ),
        dict(
            role="user",
            content=c["framework"]
            + "\n"
            + c["symptom"]
            + "\n"
            + "\n".join(f"{a}. {t}" for a, t in zip(LETTERS, c["tests"], strict=True)),
        ),
    ]


def payload(c):
    m = c["model"]
    if RATES[m].provider == "openai":
        body = dict(
            model=m,
            input=messages(c),
            store=False,
            reasoning={"effort": "low"},
            max_output_tokens=c["cap"],
        )
    else:
        body = dict(
            model=m,
            messages=messages(c),
            max_tokens=c["cap"],
            thinking={"type": "enabled"},
            reasoning_effort="low",
        )
    return json.dumps(body).encode()


def record(c, text, limited, x, y, rev):
    answer = (text or "").strip()
    ok = not limited and answer in tuple(LETTERS)
    return dict(
        model=c["model"],
        id=c["id"],
        revision=rev,
        input_tokens=x,
        output_tokens=y,
        status="limit" if limited else "candidate" if ok else "other",
        output=answer if ok else "",
    )
