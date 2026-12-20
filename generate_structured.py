"""Constrained greedy decoding over the same prompts as the direct JSON track."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path

import yaml

from agents.interaction import drive
from generate_direct import PINS, render
import run_agent

SCHEMA = Path("study/action.schema.json")
LIMIT = 112
FILES = (
    str(SCHEMA),
    "study/policy.txt",
    "scenarios/reliability.yaml",
    "scenarios/services.json",
    "agents/interaction.py",
    "run_agent.py",
    "generate_direct.py",
    "generate_structured.py",
)


def prompt_for(tok, name, request):
    messages = [
        {"role": "system", "content": Path("study/policy.txt").read_text().strip()},
        {"role": "user", "content": request},
    ]
    if name in PINS:
        return render(tok, name, messages)
    return tok.apply_chat_template(
        messages, tokenize=False, add_generation_prompt=True, enable_thinking=False
    )


def compile_index(tok):
    from outlines_core import Index, Vocabulary
    from outlines_core.json_schema import build_regex_from_schema

    # Decode in context to distinguish a space-prefixed SentencePiece token.
    prefix = tok.encode("x", add_special_tokens=False)
    tokenizer = tok.backend_tokenizer
    start = tokenizer.decode(prefix)
    special = set(tok.all_special_ids) | set(tok.eos_token_ids)
    pieces = defaultdict(list)
    for token in sorted(set(tok.get_vocab().values()) - special):
        text = tokenizer.decode(prefix + [token], skip_special_tokens=False)
        if not text.startswith(start):
            continue
        piece = text[len(start) :]
        if piece and piece.isascii() and piece.isprintable() and " " not in piece:
            pieces[piece].append(token)
    grammar = build_regex_from_schema(SCHEMA.read_text(), whitespace_pattern="")
    return Index(grammar, Vocabulary(tok.eos_token_id, dict(pieces)))


class ConstrainedGreedy:
    def __init__(self, index, eos, cache):
        self.index = index
        self.eos = eos
        self.cache = cache
        self.state = index.get_initial_state()

    def __call__(self, scores):
        import mlx.core as mx

        if self.index.is_final_state(self.state):
            return mx.array([self.eos], dtype=mx.uint32)
        if self.state not in self.cache:
            ids = sorted(self.index.get_allowed_tokens(self.state))
            if not ids or ids[-1] >= scores.shape[-1] or self.eos in ids:
                raise ValueError("Unusable token mask")
            self.cache[self.state] = mx.array(ids, dtype=mx.uint32)
        ids = self.cache[self.state]
        best = mx.argmax(mx.take(scores, ids, axis=-1), axis=-1)
        chosen = ids[best]
        self.state = self.index.get_next_state(self.state, chosen.item())
        if self.state is None:
            raise ValueError("Invalid grammar transition")
        return chosen


def check_tokens(tok, index, record):
    ids = record["token_ids"]
    if not ids or len(ids) > LIMIT:
        raise ValueError("Unexpected output length")
    state = index.get_initial_state()
    for token in ids:
        if index.is_final_state(state):
            raise ValueError("Trailing tokens")
        state = index.get_next_state(state, token)
        if state is None:
            raise ValueError("Token outside grammar")
    if tok.decode(ids, clean_up_tokenization_spaces=False) != record["answer"]:
        raise ValueError("Token decoding mismatch")
    if not index.is_final_state(state):
        if record["finish"] != "length" or len(ids) != LIMIT:
            raise ValueError("Incomplete answer without a token limit")
    elif record["finish"] != "stop" and not (
        record["finish"] == "length" and len(ids) == LIMIT
    ):
        raise ValueError("Unexpected stop reason")


def generate_one(model, tok, index, cache, text):
    from mlx_lm import stream_generate

    sampler = ConstrainedGreedy(index, tok.eos_token_id, cache)
    ids = []
    for part in stream_generate(model, tok, text, sampler=sampler, max_tokens=LIMIT):
        if part.token not in tok.eos_token_ids:
            ids.append(part.token)
    return {
        "answer": tok.decode(ids, clean_up_tokenization_spaces=False),
        "token_ids": ids,
        "finish": part.finish_reason,
    }


def run(weights, root, check):
    import mlx.core as mx
    from mlx_lm import load

    name = weights.name
    baseline = Path("study/raw") / name
    original = json.loads((baseline / "config.json").read_text())
    if (weights / "revision").read_text().strip() != original["revision"]:
        raise ValueError("Revision differs from direct JSON")
    meta = {
        "repo": original["repo"],
        "revision": original["revision"],
        "mode": "structured",
        "max_tokens": LIMIT,
        "seed": 42,
        "temperature": 0,
        "prompt_adapter": original.get("prompt_adapter", "chat-template"),
        "versions": {
            k: version(k)
            for k in ("mlx", "mlx-lm", "transformers", "tokenizers", "outlines-core")
        },
        "sha256": {f: hashlib.sha256(Path(f).read_bytes()).hexdigest() for f in FILES},
    }
    folder = root / "structured" / name
    config = folder / "config.json"
    records = folder / "completions.jsonl"
    if config.exists():
        stored = json.loads(config.read_text())
        stored.pop("started_utc")
        if stored != meta:
            raise ValueError("Changed inputs")
    elif records.exists() or check:
        raise ValueError("Missing config")
    else:
        folder.mkdir(exist_ok=True, parents=True)
        config.write_text(
            json.dumps(
                dict(meta, started_utc=datetime.now(timezone.utc).isoformat()), indent=2
            )
            + "\n"
        )
    mx.random.seed(meta["seed"])
    model, tok = load(str(weights), lazy=check)
    index = compile_index(tok)
    raw = {
        r["request"]: r["prompt_sha256"]
        for r in map(
            json.loads, (baseline / "completions.jsonl").read_text().splitlines()
        )
    }
    cache = {}
    answers = {}
    seen = set()
    if records.exists():
        for row in map(json.loads, records.read_text().splitlines()):
            if row["request"] in answers:
                raise ValueError("Duplicate prompt")
            answers[row["request"]] = row

    def predict(req):
        if req not in seen:
            text = prompt_for(tok, name, req)
            digest = hashlib.sha256(text.encode()).hexdigest()
            if req in raw and raw[req] != digest:
                raise ValueError("Prompt differs from direct JSON")
            if req not in answers:
                if check:
                    raise ValueError("Missing answer")
                row = dict(
                    request=req,
                    prompt_sha256=digest,
                    **generate_one(model, tok, index, cache, text),
                )
                check_tokens(tok, index, row)
                with records.open("a") as out:
                    out.write(json.dumps(row, ensure_ascii=False) + "\n")
                answers[req] = row
            else:
                check_tokens(tok, index, answers[req])
                if answers[req]["prompt_sha256"] != digest:
                    raise ValueError("Changed prompt")
            seen.add(req)
        return answers[req]["answer"]

    run_agent.emit = lambda event: None
    fixtures = json.loads(Path("scenarios/services.json").read_text())
    suite = yaml.safe_load(Path("scenarios/reliability.yaml").read_text())["scenarios"]
    for case in suite:
        task = json.loads(case["input"])
        service = run_agent.Services(task, fixtures[case["id"]])
        decision = drive(task, service.call, predict)
        print(name, case["id"], decision, len(answers), flush=True)
    if seen != set(answers):
        raise ValueError("Orphan answers")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("weights", type=Path)
    parser.add_argument("--root", type=Path, default=Path("runs"))
    parser.add_argument(
        "--check",
        action="store_true",
        help="Verify cached token transitions and prompts without generating",
    )
    args = parser.parse_args()
    run(args.weights, args.root, args.check)
