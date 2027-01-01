"""Trace a trusted, offline replay in a disposable checkout. Not a security sandbox."""

import json
import os
import re
import runpy
import sys
from contextlib import redirect_stdout
from pathlib import Path


def output_name(number, folder, name):
    return name == f"experiment{number}/RESULTS.md" or (
        Path(name).parent == folder
        and re.fullmatch(
            rf"(?:experiment{number}-[a-zA-Z0-9_-]+\.(?:csv|jsonl?)|summary\.csv)",
            Path(name).name,
        )
        is not None
    )


def probe(number, folder):
    base = Path.cwd()
    script = base / f"experiment{number}/replay.py"
    raw = str(folder / f"experiment{number}.jsonl")
    reads, writes = set(), set()

    def trace(event, args):
        # Catch accidental side effects such as starting an online collection.
        if event.startswith(
            ("socket.", "subprocess.", "os.exec", "os.spawn")
        ) or event in {
            "os.system",
            "os.posix_spawn",
            "os.symlink",
            "os.link",
            "os.remove",
            "os.rename",
            "os.rmdir",
            "os.truncate",
            "os.chdir",
            "os.chmod",
            "os.fork",
            "os.utime",
        }:
            raise ValueError(f"Unexpected operation during offline replay: {event}")
        if event == "os.mkdir" and not Path(args[0]).is_dir():
            raise ValueError("Replay outputs must use existing experiment directories")
        if event != "open" or isinstance(args[0], int):
            return
        path = Path(os.path.abspath(os.fsdecode(args[0])))
        flags = args[2]
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
            name = str(path.relative_to(base))
            if name != raw and not output_name(number, folder, name):
                raise ValueError(f"Unexpected replay write: {name}")
            writes.add(name)
        elif path.is_relative_to(base) and path.is_file():
            name = str(path.relative_to(base))
            if name not in writes:
                reads.add(name)

    sys.argv = [str(script)]
    sys.path.insert(0, str(script.parent))
    sys.addaudithook(trace)
    try:
        runpy.run_path(str(script), run_name="__main__")
    except SystemExit as exc:
        if exc.code not in (0, None):
            raise
    if raw not in reads:
        raise ValueError(f"Replay must read {raw} before writing any replacement")
    # Some protocols serialize the validated observations again, byte for byte.
    writes.discard(raw)
    if not writes or reads & writes:
        raise ValueError(f"Expected independent replay outputs, got {sorted(writes)}")
    return {"inputs": sorted(reads), "outputs": sorted(writes)}


if __name__ == "__main__":
    with open(os.devnull, "w") as sink, redirect_stdout(sink):
        report = probe(sys.argv[1], Path(sys.argv[2]))
    print(json.dumps(report))
