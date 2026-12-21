"""Create data files, never executable test files."""

import sys
import json
from pathlib import Path
from report import MODELS, read, OUT, build

if __name__ == "__main__":
    rows = read(OUT / "experiment006.jsonl")
    build(rows)
    for m in MODELS:
        with (Path(sys.argv[1]) / (m + ".jsonl")).open("x") as f:
            for r in rows:
                if r["model"] == m:
                    print(
                        json.dumps(
                            {
                                k: r[k]
                                for k in (
                                    "id",
                                    "model",
                                    "source",
                                    "revision",
                                    "prompt_sha256",
                                    "input_tokens",
                                    "output_tokens",
                                )
                            }
                        ),
                        file=f,
                    )
