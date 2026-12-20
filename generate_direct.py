"""MLX final-answer mode for two pinned reasoning checkpoints, without scratch tokens."""

import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import yaml
import run_agent
from agents import menu
from agents.interaction import drive

PINS = {
    "DeepSeek-R1-Distill-Qwen-7B-4bit": "21848dbf533d2518a1ef895104820d5ee51317ea",
    "gpt-oss-20b-MXFP4-Q4": "f356f2747216d7e98fee755df25987459fc19089",
}
DATE = "2026-12-19"
FILES = (
    "agents/menu.py",
    "agents/interaction.py",
    "study/policy.txt",
    "scenarios/reliability.yaml",
    "scenarios/services.json",
    "run_agent.py",
    "generate_direct.py",
)


def render(tok, name, messages):
    text = tok.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )
    if name.startswith("gpt-oss-") and text.endswith("<|start|>assistant"):
        text, changes = re.subn(
            r"(?m)^Current date: \d{4}-\d{2}-\d{2}$",
            "Current date: " + DATE,
            text,
            count=1,
        )
        if changes != 1:
            raise ValueError("Unexpected system date")
        return text + "<|channel|>final<|message|>"
    if name.startswith("DeepSeek-") and text.endswith("<｜Assistant｜><think>\n"):
        return text + "\n</think>\n\n"
    raise ValueError("Unexpected generation prefix")


def run(weights, root):
    import mlx.core as mx
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler

    name = weights.name
    started = datetime.now(timezone.utc).isoformat()
    if (weights / "revision").read_text().strip() != PINS[name]:
        raise ValueError("Unexpected revision")
    model, tok = load(str(weights))
    policy = Path("study/policy.txt").read_text().strip()
    fixtures = json.loads(Path("scenarios/services.json").read_text())
    suite = yaml.safe_load(Path("scenarios/reliability.yaml").read_text())["scenarios"]
    run_agent.emit = lambda event: None
    for mode, limit in (("menu", 8), ("raw", 112)):
        folder = root / mode / name
        folder.mkdir(exist_ok=True, parents=True)
        meta = {
            "repo": "mlx-community/" + name,
            "revision": PINS[name],
            "mode": mode,
            "max_tokens": limit,
            "temperature": 0,
            "seed": 42,
            "prompt_adapter": "final-channel"
            if name.startswith("gpt")
            else "empty-think",
            "versions": {
                k: version(k) for k in ("mlx", "mlx-lm", "transformers", "tokenizers")
            },
            "sha256": {
                f: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in FILES
            },
        }
        config = folder / "config.json"
        records = folder / "completions.jsonl"
        if config.exists():
            stored = json.loads(config.read_text())
            stored.pop("started_utc")
            if stored != meta:
                raise ValueError("Changed inputs")
        elif records.exists():
            raise ValueError("Missing prior config")
        else:
            config.write_text(
                json.dumps(dict(meta, started_utc=started), indent=2) + "\n"
            )
        mx.random.seed(meta["seed"])
        answers = {}
        seen = set()
        if records.exists():
            for line in records.read_text().splitlines():
                row = json.loads(line)
                if row["request"] in answers:
                    raise ValueError("Duplicate record")
                answers[row["request"]] = row

        def predict(req):
            messages = (
                menu.messages(req, policy)
                if mode == "menu"
                else [
                    {"role": "system", "content": policy},
                    {"role": "user", "content": req},
                ]
            )
            prompt = render(tok, name, messages)
            sha = hashlib.sha256(prompt.encode()).hexdigest()
            seen.add(req)
            if req not in answers:
                ans = generate(
                    model,
                    tok,
                    prompt=prompt,
                    sampler=make_sampler(temp=0.0),
                    max_tokens=limit,
                    verbose=False,
                )
                row = {"request": req, "prompt_sha256": sha, "answer": ans}
                with records.open("a") as out:
                    out.write(json.dumps(row, ensure_ascii=False) + "\n")
                answers[req] = row
            if answers[req]["prompt_sha256"] != sha:
                raise ValueError("Changed prompt")
            answer = answers[req]["answer"]
            return menu.decode(req, answer) if mode == "menu" else answer

        for case in suite:
            task = json.loads(case["input"])
            service = run_agent.Services(task, fixtures[case["id"]])
            decision = drive(task, service.call, predict)
            print(name, mode, case["id"], decision, len(answers), flush=True)
        if seen != set(answers):
            raise ValueError("Unused records")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("--root", type=Path, default=Path("runs/direct"))
    args = parser.parse_args()
    run(args.weights, args.root)
