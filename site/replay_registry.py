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
from replay_sources import description_files, description_snapshot


LAB_FOLDER = re.compile(r"docs/lab/(?:[a-z0-9-]+/)*[a-z0-9-]+")


def default_method(folder):
    """Freeze the reviewed protocol functions into a standalone, auditable script."""
    if not LAB_FOLDER.fullmatch(folder.as_posix()):
        raise ValueError(f"Invalid replay directory: {folder}")
    template = Path(__file__).with_name("replay_template.py").read_bytes()
    marker = b"docs/lab/__SLUG__"
    if template.count(marker) != 1:
        raise ValueError("Expected exactly one lab path in the replay template")
    template = template.replace(marker, folder.as_posix().encode("ascii"))
    # A page may precede the observations. Keep all supported protocols available
    # without importing code from the site or selecting source text from JSONL.
    for family in (
        "early",
        "late",
        "mid",
        "sources",
        "description",
        "measure",
        "prose",
    ):
        statement = re.compile(
            rf"(?:^from replay_{family} import [^\n]+\n)+".encode(), re.M
        )
        if len(statement.findall(template)) != 1:
            raise ValueError(f"Missing or duplicate {family} protocol import")
        module = Path(__file__).with_name(f"replay_{family}.py")
        source = b"\n" + module.read_bytes().strip() + b"\n"
        template = statement.sub(lambda _: source, template)
    if b"from replay_" in template:
        raise ValueError("Unresolved import in the replay template")
    return template


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def discover(root, builtins):
    """Keep missing scripts separate until the existing inventory is validated."""
    methods, missing = {}, {}
    for page in lab_pages(root / "docs").values():
        n = page.number
        if not n or n in builtins:
            continue
        script = root / f"experiment{n}/replay.py"
        if script.parent.is_symlink() or script.is_symlink():
            raise ValueError(f"Unsafe replay path: {script}")
        folder = page.folder.relative_to(root)
        raw = page.folder / f"experiment{n}.jsonl"
        if (
            not re.fullmatch("[0-9]{3,}", n)
            or n != f"{int(n):03d}"
            or not LAB_FOLDER.fullmatch(folder.as_posix())
            or (script.parent.exists() and not script.parent.is_dir())
            or (script.exists() and not script.is_file())
            or raw.is_symlink()
            or (raw.exists() and not raw.is_file())
        ):
            raise ValueError(f"Unsafe page, method or data for experiment {n}")
        if not script.exists():
            missing[n] = folder
        else:
            methods[n] = folder
    return methods, missing


def generate(stage, methods, missing):
    """Prepare scripts in the same disposable tree as the two verification runs."""
    scripts = []
    for n, folder in missing.items():
        name = Path(f"experiment{n}/replay.py")
        target = stage / name
        target.parent.mkdir(exist_ok=True)
        source = default_method(folder)
        compile(source, str(name), "exec")
        with target.open("xb") as f:
            f.write(source)
        scripts.append(name)
        if (stage / folder / f"experiment{n}.jsonl").is_file():
            methods[n] = folder
        else:
            print(f"Prepared {name}. Waiting for experiment{n}.jsonl to register it.")
    return scripts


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
    # The lab page is also a destination. Track just the authored declarations
    # via the verified counts file, including protocols that may arrive later.
    counts = folder / f"experiment{n}-counts.json"
    if (
        str(folder / "index.html") in paths["inputs"]
        and str(counts) in paths["outputs"]
    ):
        summary = json.loads((stage / counts).read_text(encoding="utf-8"))
        experiment = Path(f"experiment{n}")
        expected = description_snapshot(stage / folder, stage / experiment)[1]
        if (
            not isinstance(summary, dict)
            or summary.get("description_sha256") != expected
        ):
            raise ValueError(f"Unverified description inputs for experiment {n}")
        sources = {str(p) for p in description_files(folder, experiment)}
        paths["inputs"] = [p for p in paths["inputs"] if p not in sources]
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
    counts = folder / f"experiment{n}-counts.json"
    if str(counts) in prior and str(counts) in outputs:
        old = json.loads((root / counts).read_text(encoding="utf-8"))
        if isinstance(old, dict) and old.get("metric") == "described":
            fresh = json.loads((stage / counts).read_text(encoding="utf-8"))
            if not isinstance(fresh, dict) or fresh.get("metric") != "described":
                raise ValueError(f"Lost the declared primary metric for experiment {n}")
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
