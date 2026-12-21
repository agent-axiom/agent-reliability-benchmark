"""Deliver a deterministic archive. Private packs can only be staged outside the checkout."""

import hashlib
from zipfile import ZipInfo, ZipFile, ZIP_DEFLATED
import sys
from pathlib import Path
from lab import HERE, cases


def bundle(destination, pack=None):
    target = destination.resolve()
    if pack and target.is_relative_to(HERE.parent):
        raise ValueError("Keep the paid bundle outside the repository")
    files = [
        HERE / name
        for name in (
            "run.py",
            "lab.py",
            "crash.py",
            "example_adapter.py",
            "report.py",
            "QUICKSTART.md",
            "free.jsonl",
        )
    ]
    if pack:
        if (
            pack.name != "pro.jsonl"
            or len(cases(pack)) != 100
            or hashlib.sha256(pack.read_bytes()).hexdigest()
            != (HERE / "pack.sha256").read_text().split()[0]
        ):
            raise ValueError("Unexpected pack")
        files.extend([pack, HERE / "pack.sha256"])
    with ZipFile(target, "w") as archive:
        for f in files:
            archive.writestr(
                ZipInfo(f.name), f.read_bytes(), compress_type=ZIP_DEFLATED
            )


if __name__ == "__main__":
    bundle(Path(sys.argv[1]), Path(sys.argv[2]) if len(sys.argv) > 2 else None)
