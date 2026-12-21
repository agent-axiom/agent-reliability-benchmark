"""Stage public data for the Hub. Accept only a fresh destination."""

from pathlib import Path
import sys
from zipfile import ZipFile
from release import HERE, LAB, ROOT, FREE, check, verify, read


def stage(out):
    if len(FREE) != 20:
        raise ValueError("fixture count")
    rows = verify(read(LAB / "traces.jsonl"), FREE)
    check(rows, read(LAB / "scores.jsonl"))
    archive = LAB / "chaos-free.zip"
    with ZipFile(archive) as z:
        names = {
            "run.py",
            "lab.py",
            "crash.py",
            "example_adapter.py",
            "report.py",
            "QUICKSTART.md",
            "free.jsonl",
        }
        if set(z.namelist()) != names or len(z.namelist()) != len(names):
            raise ValueError("archive manifest")
        for name in names:
            if z.read(name) != (HERE / name).read_bytes():
                raise ValueError(name)
    out.mkdir()
    for source, name in (
        (archive, "chaos-free.zip"),
        (HERE / "free.jsonl", "chaos-free.jsonl"),
        (LAB / "traces.jsonl", "chaos-traces.jsonl"),
        (LAB / "scores.jsonl", "chaos-scores.jsonl"),
        (ROOT / "cloud/dataset-card.md", "README.md"),
    ):
        (out / name).write_bytes(source.read_bytes())


if __name__ == "__main__":
    stage(Path(sys.argv[1]))
