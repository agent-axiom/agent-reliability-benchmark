"""Register a numbered lab by reproducing its own no-argument offline replay."""

import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

from lab_pages import lab_pages
from replay_probe import output_name


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def discover(root, builtins):
    methods = {}
    for page in lab_pages(root / "docs").values():
        n = page.number
        if not n or n in builtins:
            continue
        script = root / f"experiment{n}/replay.py"
        if script.parent.is_symlink() or script.is_symlink():
            raise ValueError(f"Unsafe replay path: {script}")
        if not script.exists():
            print(
                f"Experiment {n} has page sync only. Add experiment{n}/replay.py for data replay.",
                file=sys.stderr,
            )
            continue
        folder = page.folder.relative_to(root)
        if (
            not re.fullmatch("[0-9]{3,}", n)
            or n != f"{int(n):03d}"
            or not re.fullmatch(r"docs/lab/(?:[a-z0-9-]+/)*[a-z0-9-]+", str(folder))
            or not script.is_file()
            or not (page.folder / f"experiment{n}.jsonl").is_file()
        ):
            raise ValueError(
                f"Expected a numbered page, replay.py and experiment{n}.jsonl for {n}"
            )
        methods[n] = folder
    return methods


def validate_method(n, folder, group):
    inputs, outputs = group["inputs"], group["outputs"]
    if (
        f"experiment{n}/replay.py" not in inputs
        or str(folder / f"experiment{n}.jsonl") not in inputs
        or set(inputs).intersection(outputs)
        or not outputs
        or any(not output_name(n, folder, name) for name in outputs)
    ):
        raise ValueError(f"Unexpected replay inputs or outputs for {n}")
    # A later study may import an earlier design or pin a published control.
    for name in inputs:
        if not re.fullmatch(
            r"(?:docs/lab|experiment[0-9]{3,}|bench02|cloud)/(?:[\w-]+/)*[\w.-]+\.(?:py|csv|jsonl?|txt|md|js)",
            name,
        ):
            raise ValueError(f"Unexpected replay input for {n}: {name}")


def run(stage, n, folder):
    print(f"Verifying experiment{n}/replay.py", flush=True)
    try:
        result = subprocess.run(
            [
                sys.executable,
                "-IBS",
                str(Path(__file__).with_name("replay_probe.py")),
                n,
                str(folder),
            ],
            cwd=stage,
            env={"PATH": os.defpath, "HOME": str(stage.parent)},
            check=True,
            capture_output=True,
            timeout=240,
        )
    except subprocess.SubprocessError as exc:
        detail = (exc.stderr or b"")[-1500:].decode(errors="replace")
        raise ValueError(f"Offline replay failed for experiment {n}\n{detail}") from exc
    paths = json.loads(result.stdout)
    validate_method(n, folder, paths)
    group = {}
    for kind in ("inputs", "outputs"):
        group[kind] = {}
        for name in paths[kind]:
            path = stage / name
            if path.resolve() != path or not path.is_file():
                raise ValueError(f"Unsafe replay file: {name}")
            group[kind][name] = digest(path)
    return group


def verify(root, stage, n, folder, previous):
    raw = stage / folder / f"experiment{n}.jsonl"
    evidence = digest(raw)
    group = run(stage, n, folder)
    outputs = group["outputs"]
    prior = previous["outputs"] if previous else {}
    if previous and (
        not prior.keys() <= outputs.keys() or outputs.keys() & previous["inputs"].keys()
    ):
        raise ValueError(f"Replay changed the role of a recorded file for {n}")
    files = set()
    for name, version in outputs.items():
        published = root / name
        if not published.exists():
            files.add(Path(name))
        elif (current := digest(published)) != version:
            if current != prior.get(name):
                raise ValueError(f"Edited file disagrees with protocol replay: {name}")
            files.add(Path(name))
    # Ensure the method can regenerate every output from its inputs alone.
    if group != previous:
        for name in outputs:
            (stage / name).unlink()
        if digest(raw) != evidence or run(stage, n, folder) != group:
            raise ValueError(f"Experiment {n} is not reproducible from recorded inputs")
    if digest(raw) != evidence:
        raise ValueError(f"Replay changed the observations for {n}")
    return group, files
