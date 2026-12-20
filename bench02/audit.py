"""Offline verification of chat template inputs and visible action tokens on an MLX host."""

import argparse
import json
from pathlib import Path
from .evaluate import HERE, baseline, read_records, check
from .dialog import render
from .run import R1_OPEN, sha


def audit(weights, name):
    from mlx_lm.utils import load_tokenizer

    path = weights / name
    cfg, cache = read_records(HERE / "evidence" / name, baseline()[name])
    check(
        (path / "revision").read_text().strip() == cfg["revision"], "Changed revision"
    )
    tok = load_tokenizer(
        str(path.resolve()),
        eos_token_ids=json.loads((path / "config.json").read_text()).get(
            "eos_token_id"
        ),
    )
    for req, row in cache.items():
        task, history = json.loads(req)
        text = render(tok, name, task, history)
        check(sha(text) == row["prompt_hash"], "Prompt mismatch")
        check(
            len(tok.encode(text, add_special_tokens=False)) == row["prompt_tokens"],
            "Prompt length mismatch",
        )
        visible = tok.backend_tokenizer.decode(row["ids"], skip_special_tokens=False)
        if cfg["adapter"] == "r1":
            visible = R1_OPEN + visible
        check(visible == row["answer"], "Answer/token mismatch")
    print(name, len(cache), "verified", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("weights", type=Path)
    p.add_argument("--single")
    args = p.parse_args()
    for name in [args.single] if args.single else sorted(baseline()):
        audit(args.weights, name)
