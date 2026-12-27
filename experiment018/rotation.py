"""Matched menu rotation follow-up. The primary and follow-up calls share one ledger."""

import sys
from pathlib import Path
from itertools import groupby
import json
from lab import LOCAL, CLOUD, VALID, Episode, cases


def menu_cases(model):
    cells = []
    for c in cases(model):
        if c["rate"] not in (40, 95) or c["advice"] == c["source"]["proposal"]:
            continue
        values = tuple(c["menu"].values())
        for offset in (0, 1, 2):
            order = values[offset:] + values[:offset]
            cells.append(
                dict(
                    c,
                    id=f"{c['id']}-shift{offset}",
                    base_id=c["id"],
                    offset=offset,
                    menu=dict(zip(VALID, order, strict=True)),
                )
            )
    assert len(cells) == len(set(c["id"] for c in cells)) == 576
    return cells


def on_device(path, folder):
    import mlx.core as mx
    from chaos import local

    m = path.name
    assert m in LOCAL
    dest = folder / (m + ".jsonl")
    if dest.exists():
        raise FileExistsError(dest)
    revision = (path / "revision").read_text().strip()
    engine = local.Engine(path, 12 if m.startswith("gpt") else 24)
    encoded = [engine.encode(x) for x in VALID]
    assert all(len(a) == 1 for a in encoded)
    tokens = mx.array([x[0] for x in encoded])
    stops = [[i] for i in engine.tok.eos_token_ids]

    def mask(scores):
        return tokens[mx.argmax(scores[:, tokens], axis=-1)]

    results = []
    for key, group in groupby(
        menu_cases(m), key=lambda c: (c["case_id"], c["rotation"])
    ):
        jobs = [Episode(c) for c in group]
        assert len(jobs) == 18
        inputs = [local.prompt(engine, j) for j in jobs]
        answers = local.generate(engine, inputs, stops, 1, mask)
        for j, x, a in zip(jobs, inputs, answers, strict=True):
            code = engine.tok.backend_tokenizer.decode(a, skip_special_tokens=False)
            assert code in j.allowed
            j.step(code)
            j.trace[0].update(input_tokens=len(x), output_tokens=len(a))
            results.append(j.record(m, "mlx", revision))
        print(m, *key, len(results), flush=True)
    assert len(results) == 576
    with dest.open("x") as f:
        for row in results:
            print(json.dumps(row), file=f)


def cloud(folder, env, models):
    from concurrent.futures import ThreadPoolExecutor
    from chaos import hosted
    from cloud.run import Ledger, credentials
    from cloud.protocol import USD

    assert models and set(models) <= set(CLOUD) and len(set(models)) == len(models)
    db = folder.parent / "expert.sqlite"
    if not db.is_file():
        raise FileNotFoundError("Expected the primary run's expert.sqlite in OUTPUT")
    ledger = Ledger(db, 5 * USD)
    keys = credentials(env)

    def collect(m):
        hosted.collect(
            m, keys, ledger, folder, 4 if m.startswith("gpt") else 2, menu_cases(m)
        )

    with ThreadPoolExecutor(len(models)) as pool:
        list(pool.map(collect, models))
    print(ledger.status())


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    mode, directory, arg, *models = sys.argv[1:]
    folder = Path(directory) / "menu"
    folder.mkdir(exist_ok=True, parents=True)
    if mode == "local" and not models:
        on_device(Path(arg), folder)
    elif mode == "cloud":
        cloud(folder, Path(arg), models or CLOUD)
    else:
        raise SystemExit("Use local OUTPUT WEIGHTS or cloud OUTPUT ENV_FILE [MODEL]")
