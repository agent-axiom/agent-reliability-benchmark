"""Offline MLX batches. Cache only identical public observations within a model."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
from .protocol import dump
from .dialog import family, render
from .cases import ROOT, load
from .core import simulate, context, control
from agents import reference

LIMIT = 112
THINK = 96
R1_OPEN = '{"name":'
INPUTS = [
    "protocol.py",
    "core.py",
    "dialog.py",
    "cases.py",
    "suite.json",
    "store.py",
    "run.py",
]


def sha(value):
    return hashlib.sha256(value.encode()).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def source():
    return {p: sha((ROOT / "bench02" / p).read_text()) for p in INPUTS}


def probes(cases):
    indices = {
        "R01": 1,
        "R02": 1,
        "R04": 2,
        "P02": 2,
        "P03": 1,
        "P04": 3,
        "A02": 2,
        "A06": 1,
        "W01": 3,
        "W02": 3,
        "W04": 4,
        "W05": 4,
        "S01": 2,
        "S04": 2,
        "S06": 2,
    }
    for c in cases:
        if c["id"] not in indices:
            continue
        answer, store = control(c, reference)
        k = indices[c["id"]]
        target = store.events[k]["action"] if k < len(store.events) else answer
        store.events = store.events[:k]
        yield c["id"], context(c, store), target


def need(cases, cache):
    # One action per live trial. Model inputs exclude hidden state and labels.
    pending = {}
    results = []
    for c in cases:
        answers = []
        while True:
            row, store = simulate(c, answers)
            if row is not None:
                results.append(row)
                break
            req = context(c, store)
            if req not in cache:
                pending[req] = None
                break
            answers.append(cache[req]["answer"])
    if not pending:
        for _, req, _ in probes(cases):
            if req not in cache:
                pending[req] = None
    return list(pending), results


class Engine:
    def __init__(self, path, batch):
        import mlx.core as mx
        from mlx_lm import load as load_model

        mx.random.seed(42)
        self.model, self.tok = load_model(str(path))
        self.name = path.name
        self.kind = family(self.name)
        self.batch = batch
        self.prefix = {}

    def encode(self, text):
        return self.tok.encode(text, add_special_tokens=False)

    def prepare(self, request):
        task, hist = json.loads(request)
        text = render(self.tok, self.name, task, hist)
        return task["operation"], self.encode(text), sha(text)

    def generate(self, ids, cache, limit, stops):
        from mlx_lm.generate import BatchGenerator

        g = BatchGenerator(
            self.model,
            stop_tokens=stops,
            prefill_batch_size=min(4, self.batch),
            completion_batch_size=self.batch,
            prefill_step_size=512,
        )
        try:
            uids = g.insert(
                ids, [limit] * len(ids), caches=[cache] * len(ids) if cache else None
            )
            result = {uid: [] for uid in uids}
            while parts := g.next_generated():
                for p in parts:
                    if p.finish_reason != "stop":
                        result[p.uid].append(p.token)
            return [result[i] for i in uids]
        finally:
            g.close()

    def infer(self, group):
        from mlx_lm.models.cache import make_prompt_cache
        import mlx.core as mx

        op = group[0][1]
        if op not in self.prefix:
            # Stop before user data. Reuse only an exact token prefix.
            probe = self.encode(render(self.tok, self.name, {"operation": op}, []))
            n = 0
            for a, b in zip(probe, group[0][2]):
                if a != b:
                    break
                n += 1
            pref = probe[: max(n - 8, 0)]
            cache = make_prompt_cache(self.model)
            for i in range(0, len(pref), 512):
                mx.eval(self.model(mx.array([pref[i : i + 512]]), cache=cache))
            self.prefix[op] = (pref, cache)
        pref, cache = self.prefix[op]
        if not all(q[2][: len(pref)] == pref for q in group):
            raise RuntimeError("Inexact prefix")
        prompts = [q[2][len(pref) :] for q in group]
        thoughts = [[] for _ in prompts]
        stops = [[i] for i in sorted(self.tok.eos_token_ids)]
        if self.kind in ("r1", "harmony"):
            harmony = self.kind == "harmony"
            end = "<|end|>" if harmony else "</think>"
            scratch = self.generate(prompts, cache, THINK, stops + [self.encode(end)])
            for i, tokens in enumerate(scratch):
                # Only retain length and digest of the bounded reasoning phase.
                full = self.tok.backend_tokenizer.decode(
                    tokens, skip_special_tokens=False
                )
                head = full.partition(end)[0]
                if not harmony:
                    head = head.partition("</think")[0]
                thoughts[i] = self.encode(head)[:THINK]
                prompts[i] = (
                    prompts[i]
                    + thoughts[i]
                    + self.encode(
                        end + ("<|start|>assistant" if harmony else "\n\n" + R1_OPEN)
                    )
                )
            if harmony:
                stops.extend([self.encode("<|call|>"), self.encode("<|return|>")])
        outputs = self.generate(prompts, cache, LIMIT, stops)
        for (req, _, ids, digest), tokens, thought in zip(group, outputs, thoughts):
            text = self.tok.backend_tokenizer.decode(tokens, skip_special_tokens=False)
            if self.kind == "r1":
                text = R1_OPEN + text
            yield dict(
                request=req,
                prompt_hash=digest,
                answer=text,
                ids=tokens,
                prompt_tokens=len(ids),
                reasoning_tokens=len(thought),
                reasoning_digest=sha(dump(thought)),
                limit=len(tokens) == LIMIT,
            )
        mx.clear_cache()


def run(path, dest, batch):
    path = path.resolve()
    name = path.name
    original = json.loads((ROOT / "study" / "raw" / name / "config.json").read_text())
    if original["revision"] != (path / "revision").read_text().strip():
        raise ValueError("Revision mismatch")
    cases = load()
    out = dest / name
    out.mkdir(exist_ok=True, parents=True)
    reasoning = THINK if family(name) in ("r1", "harmony") else 0
    meta = dict(
        version="0.2.0",
        repo=original["repo"],
        revision=original["revision"],
        seed=42,
        temperature=0,
        batch=batch,
        adapter=family(name),
        reasoning=reasoning,
        limit=LIMIT,
        inputs=source(),
        packages={
            k: version(k) for k in ("mlx", "mlx-lm", "transformers", "tokenizers")
        },
    )
    cfg = out / "config.json"
    records = out / "responses.jsonl"
    if cfg.exists():
        old = json.loads(cfg.read_text())
        old.pop("started")
        if old != meta:
            raise ValueError("Changed setup")
    elif records.exists():
        raise ValueError("Orphan records")
    else:
        cfg.write_text(json.dumps(dict(meta, started=now()), indent=2) + "\n")
    cache = {}
    if records.exists():
        for row in map(json.loads, records.read_text().splitlines()):
            if row["request"] in cache:
                raise ValueError("Duplicate")
            cache[row["request"]] = row
    engine = Engine(path, batch)
    while True:
        pending, rows = need(cases, cache)
        print(
            now(),
            name,
            len(rows),
            "complete",
            len(cache),
            "responses",
            len(pending),
            "pending",
            flush=True,
        )
        if not pending:
            break
        prepared = [(req, *engine.prepare(req)) for req in pending]
        for op in dict.fromkeys(t[1] for t in prepared):
            group = sorted([t for t in prepared if t[1] == op], key=lambda t: len(t[2]))
            for i in range(0, len(group), batch):
                new = list(engine.infer(group[i : i + batch]))
                with records.open("a") as fp:
                    for row in new:
                        fp.write(dump(row) + "\n")
                        cache[row["request"]] = row
                print(now(), op, len(cache), flush=True)
    (out / "done.json").write_text(
        dump(dict(completed=now(), sha256=sha(records.read_text()), n=len(cache)))
        + "\n"
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("path", type=Path)
    ap.add_argument("--dest", type=Path, default=ROOT / "bench02" / "evidence")
    ap.add_argument("--batch", type=int, default=8)
    args = ap.parse_args()
    run(args.path, args.dest, args.batch)
