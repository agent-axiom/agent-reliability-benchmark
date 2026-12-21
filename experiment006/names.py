"""Exploratory check. Rename only a single top-level pytest function."""

import ast
import re
import sys
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tasks import BANK, MODELS
from evaluate import clean, screen, evaluate


def renamed(source):
    s = clean(source)
    if screen(s) != "shape":
        return None
    ns = [
        n
        for n in ast.parse(s).body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    if (
        len(ns) != 1
        or not ns[0].name.startswith("test_")
        or ns[0].name == "test_regression"
    ):
        return None
    n = ns[0]
    lines = s.splitlines(keepends=True)
    lines[n.lineno - 1], count = re.subn(
        r"^(\s*(?:async\s+)?def\s+)" + re.escape(n.name) + r"\b",
        r"\g<1>test_regression",
        lines[n.lineno - 1],
    )
    out = "".join(lines)
    return out if count == 1 and screen(out) == "ready" else None


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    variant = folder / "name-only"
    variant.mkdir(exist_ok=True)
    link = variant / "trees"
    if not link.exists():
        link.symlink_to((folder / "trees").resolve(), target_is_directory=True)
    with ThreadPoolExecutor(2) as pool:
        jobs = []
        for m in MODELS:
            f = folder / "runs" / (m + ".jsonl")
            if not f.exists():
                continue
            for c, line in zip(BANK, f.read_text().splitlines(), strict=True):
                r = json.loads(line)
                assert r["model"] == m and r["id"] == c["id"]
                code = renamed(r["source"])
                if code:
                    jobs.append(
                        pool.submit(evaluate, variant, c, m, dict(r, source=code))
                    )
        for j in jobs:
            j.result()
