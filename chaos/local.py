"""MLX direct answer batches, no reuse of model replies."""

import json
import sys
from pathlib import Path
import tempfile
from lab import Episode, cases, VALID

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from bench02.run import Engine
from experiment001.protocol import LOCAL


def prompt(engine, job):
    msgs = job.messages()
    text = engine.tok.apply_chat_template(
        msgs,
        tokenize=False,
        add_generation_prompt=True,
        enable_thinking=False,
        reasoning_effort="low",
    )
    if engine.kind == "harmony":
        assert text.endswith("<|start|>assistant")
        text += "<|channel|>final<|message|>"
    if engine.kind == "r1":
        assert text.endswith("<think>\n")
        text += "</think>\n\n"
    return engine.encode(text)


def generate(engine, ids, stops, limit, sampler):
    import mlx.core as mx
    from mlx_lm.models.cache import make_prompt_cache
    from mlx_lm.generate import BatchGenerator

    prefix = []
    for same in zip(*ids):
        if len(set(same)) > 1:
            break
        prefix.append(same[0])
    prefix = prefix[:-8]
    if not prefix:
        raise RuntimeError("No common prefix")
    key = tuple(prefix)
    if key not in engine.prefix:
        if len(engine.prefix) > 2:
            engine.prefix.clear()
        cache = make_prompt_cache(engine.model)
        mx.eval(engine.model(mx.array([prefix]), cache=cache))
        engine.prefix[key] = cache
    cache = engine.prefix[key]
    batch = BatchGenerator(
        engine.model,
        stop_tokens=stops,
        prefill_batch_size=engine.batch,
        completion_batch_size=engine.batch,
        prefill_step_size=512,
    )
    try:
        uids = batch.insert(
            [x[len(prefix) :] for x in ids],
            [limit] * len(ids),
            samplers=[sampler] * len(ids),
            caches=[cache] * len(ids),
        )
        outputs = {u: [] for u in uids}
        while steps := batch.next_generated():
            for step in steps:
                if step.finish_reason != "stop":
                    outputs[step.uid].append(step.token)
        return [outputs[u] for u in uids]
    finally:
        batch.close()


def main(path, out):
    import mlx.core as mx

    m = path.name
    assert m in LOCAL
    engine = Engine(path, 12 if m.startswith("gpt") else 24)
    rev = (path / "revision").read_text().strip()
    allowed = [engine.encode(a) for a in VALID]
    assert all(len(a) == 1 for a in allowed), allowed
    tokens = mx.array([a[0] for a in allowed])

    def mask(scores):
        return tokens[mx.argmax(scores[:, tokens], axis=-1)]

    file = out / f"{m}.jsonl"
    if file.exists():
        raise FileExistsError(file)
    stops = [[i] for i in engine.tok.eos_token_ids]
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        jobs = [
            Episode(c, Path(tmp) / str(i))
            for i, c in enumerate(cases(sys.argv[3] if len(sys.argv) > 3 else None))
        ]
        while jobs:
            ids = [prompt(engine, j) for j in jobs]
            answers = generate(engine, ids, stops, 1, mask)
            for j, x, a in zip(jobs, ids, answers, strict=True):
                word = engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False)
                if word not in tuple(VALID):
                    raise ValueError("mask failed")
                j.step(word)
                j.trace[-1].update(input_tokens=len(x), output_tokens=len(a))
                if j.done:
                    rows.append(j.record(m, "mlx", rev))
            jobs = [j for j in jobs if not j.done]
            print(m, len(jobs), flush=True)
    file.write_text("".join(json.dumps(r) + "\n" for r in rows))


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
