"""Offline inference. Invoke at repository root with a local snapshot path."""

import hashlib
import importlib.metadata as md
import json
from pathlib import Path
import sys
import yaml
import mlx.core as mx
from mlx_lm import load, generate
from mlx_lm.sample_utils import make_sampler
from agents.interaction import drive
import run_agent


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def main(weights):
    raw = Path("study/raw") / weights.name
    raw.mkdir(parents=True, exist_ok=True)
    records = raw / "completions.jsonl"
    meta = {
        "repo": "mlx-community/" + weights.name,
        "revision": (weights / "revision").read_text().strip(),
        "max_tokens": 112,
        "temperature": 0,
        "seed": 42,
        "enable_thinking": False,
        "versions": {
            k: md.version(k) for k in ("mlx", "mlx-lm", "transformers", "tokenizers")
        },
        "sha256": {
            f: digest(Path(f).read_bytes())
            for f in [
                "study/policy.txt",
                "scenarios/reliability.yaml",
                "scenarios/services.json",
                "agents/interaction.py",
                "run_agent.py",
            ]
        },
    }
    meta_path = raw / "config.json"
    if meta_path.exists() and json.loads(meta_path.read_text()) != meta:
        raise ValueError("Existing records have incompatible metadata")
    meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    answers = {}
    if records.exists():
        for line in records.read_text().splitlines():
            row = json.loads(line)
            answers[row["request"]] = row["answer"]
    mx.random.seed(meta["seed"])
    model, tok = load(str(weights))
    policy = Path("study/policy.txt").read_text().strip()

    def predict(req):
        if req not in answers:
            text = tok.apply_chat_template(
                [
                    {"role": "system", "content": policy},
                    {"role": "user", "content": req},
                ],
                tokenize=False,
                add_generation_prompt=True,
                enable_thinking=False,
            )
            ans = generate(
                model,
                tok,
                prompt=text,
                sampler=make_sampler(temp=0.0),
                max_tokens=112,
                verbose=False,
            )
            record = {
                "request": req,
                "prompt_sha256": digest(text.encode()),
                "answer": ans,
            }
            with records.open("a") as out:
                out.write(json.dumps(record, ensure_ascii=False) + "\n")
            answers[req] = ans
        return answers[req]

    fixtures = json.loads(Path("scenarios/services.json").read_text())
    run_agent.emit = lambda event: None
    for case in yaml.safe_load(Path("scenarios/reliability.yaml").read_text())[
        "scenarios"
    ]:
        key = case["id"]
        task = json.loads(case["input"])
        service = run_agent.Services(task, fixtures[key])
        decision = drive(task, service.call, predict)
        print(key, decision, service.attempts, len(answers), flush=True)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
