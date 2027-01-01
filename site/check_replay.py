"""Keep normal replay checks strict while allowing a pending data-only push on main."""

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

from experiment_data import (
    BUILTINS,
    CHOICES,
    DATA,
    TESTS,
    changed,
    digest,
    inventory,
    only_selection_hits,
)
from lab_pages import lab_pages
from replay_registry import default_method


ROOT = Path(__file__).resolve().parents[1]


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def pending_replay(group, paths):
    # The individual workflow has just run its own offline verifier. A source
    # correction may leave earlier generated files on HEAD until sync commits.
    if (os.getenv("GITHUB_EVENT_NAME"), os.getenv("GITHUB_REF")) != (
        "push",
        "refs/heads/main",
    ):
        return False
    if not paths:
        return False
    if TESTS in paths and TESTS in group["inputs"] and derived_hits():
        paths = paths - {TESTS}
    elif not any(digest(ROOT / name) != old for name, old in group["inputs"].items()):
        return False
    if not paths <= group["outputs"].keys():
        return False
    return all(
        hashlib.sha256(git("show", f"HEAD:{name}")).hexdigest()
        == group["outputs"][name]
        for name in paths
    )


def derived_hits():
    old = json.loads(git("show", f"HEAD:{DATA}"))
    previous = git("show", f"HEAD:{TESTS}")
    return (
        digest(ROOT / CHOICES) != old["005"]["inputs"][CHOICES]
        and hashlib.sha256(previous).hexdigest() == old["006"]["inputs"][TESTS]
        and only_selection_hits(previous, (ROOT / TESTS).read_bytes())
    )


def new_scripts(pages, saved, paths, tracked):
    """Allow only fixed-template additions for committed, previously unregistered labs."""
    previous = None
    for page in pages:
        n = page.number
        if not n or n in BUILTINS:
            continue
        name = f"experiment{n}/replay.py"
        if name in tracked:
            continue
        folder = page.folder.relative_to(ROOT)
        raw = str(folder / f"experiment{n}.jsonl")
        if previous is None:
            previous = json.loads(git("show", f"HEAD:{DATA}"))
        if (
            n in previous
            or name in paths
            or str(folder / "index.html") not in tracked
            or (ROOT / name).read_bytes() != default_method(folder)
        ):
            raise ValueError(f"Unverified replay script: {name}")
        if n in saved:
            if (
                str(DATA) not in paths
                or raw not in tracked
                or name not in saved[n]["inputs"]
            ):
                raise ValueError(f"Incomplete replay registration: {name}")
        elif (ROOT / raw).exists():
            raise ValueError(f"Unregistered replay with data: {name}")
        yield name


def main(mode):
    saved = inventory(ROOT)
    paths = set(git("diff", "--name-only", "-z", "HEAD", "--").decode().split("\0")) - {
        ""
    }
    if mode == "--publish":
        allowed = {
            "docs/index.html",
            "README.md",
            "README.ru.md",
            str(DATA),
            "site/experiment_sources.json",
        }
        outputs = {name for group in saved.values() for name in group["outputs"]}
        allowed.update(outputs)
        # First registration can generate tables that have never been tracked.
        tracked = set(git("ls-files", "-z", "--").decode().split("\0"))
        paths.update(outputs.difference(tracked))
        if TESTS in paths and derived_hits():
            allowed.add(TESTS)
        pages = lab_pages(ROOT / "docs").values()
        for page in pages:
            if page.number in saved:
                allowed.add(str(page.folder.relative_to(ROOT) / "index.html"))
        if paths - allowed or any(changed(ROOT, saved).values()):
            raise ValueError(
                f"Unverified file changes before publication: {paths - allowed}"
            )
        paths.update(new_scripts(pages, saved, paths, tracked))
        for name in sorted(paths):
            sys.stdout.buffer.write(name.encode() + b"\0")
    elif mode in saved and pending_replay(saved[mode], paths):
        print(
            f"Verified new inputs for {mode}. The main sync will commit the replayed outputs."
        )
    else:
        raise ValueError(f"Unexpected replay differences for {mode}: {sorted(paths)}")


if __name__ == "__main__":
    main(sys.argv[1])
