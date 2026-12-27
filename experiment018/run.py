"""Run one MLX checkpoint, all hosted configurations or one interrupted hosted model."""

import json
import sys
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from itertools import groupby

import lab
from chaos import hosted, local
from cloud.run import Ledger, credentials
from cloud.protocol import USD


def on_device(path, out):
    import mlx.core as mx

    m = path.name
    assert m in lab.LOCAL
    dest = out / (m + ".jsonl")
    if dest.exists():
        raise FileExistsError(dest)
    rev = (path / "revision").read_text().strip()
    engine = local.Engine(path, 12 if m.startswith("gpt") else 24)
    encoded = [engine.encode(x) for x in lab.VALID]
    assert all(len(a) == 1 for a in encoded)
    tokens = mx.array([a[0] for a in encoded])
    stops = [[i] for i in engine.tok.eos_token_ids]

    def mask(scores):
        return tokens[mx.argmax(scores[:, tokens], axis=-1)]

    results = []
    # Same case and proposal share a prefix. Every advice decision has its own context.
    for key, group in groupby(
        lab.cases(m), key=lambda c: (c["case_id"], c["rotation"])
    ):
        jobs = [lab.Episode(c) for c in group]
        assert len(jobs) == 17
        ids = [local.prompt(engine, j) for j in jobs]
        answers = local.generate(engine, ids, stops, 1, mask)
        for j, x, a in zip(jobs, ids, answers, strict=True):
            word = engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False)
            if word not in j.allowed:
                raise ValueError("mask failed")
            j.step(word)
            j.trace[0].update(input_tokens=len(x), output_tokens=len(a))
            results.append(j.record(m, "mlx", rev))
        print(m, *key, len(results), flush=True)
    assert len(results) == 544
    with dest.open("x") as f:
        for row in results:
            print(json.dumps(row), file=f)


def cloud(out, env, models):
    assert models and set(models) <= set(lab.CLOUD) and len(set(models)) == len(models)
    ledger = Ledger(out / "expert.sqlite", 5 * USD)
    keys = credentials(env)

    def collect(m):
        hosted.collect(
            m, keys, ledger, out, 4 if m.startswith("gpt") else 2, lab.cases(m)
        )

    with ThreadPoolExecutor(len(models)) as pool:
        list(pool.map(collect, models))
    print(ledger.status())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    mode, directory, arg, *models = sys.argv[1:]
    out = Path(directory)
    out.mkdir(exist_ok=True, parents=True)
    if mode == "local" and not models:
        on_device(Path(arg), out)
    elif mode == "cloud":
        cloud(out, Path(arg), models or lab.CLOUD)
    else:
        raise SystemExit("Use local OUTPUT WEIGHTS or cloud OUTPUT ENV_FILE [MODEL]")
