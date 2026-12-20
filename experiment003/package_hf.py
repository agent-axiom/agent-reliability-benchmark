"""Stage only new public files for the existing Hugging Face dataset."""

from pathlib import Path
import sys
from build_panel import LAB, ROOT, DATA, load, verify


def package(out):
    verify(load())
    out.mkdir(exist_ok=True)
    diag = LAB.parent / "recovery/diagnostics"
    s = (diag / "index.html").read_text()
    for name in ("../panel.js", "diagnostics.js"):
        tag = f'<script src="{name}"></script>'
        if s.count(tag) != 1:
            raise ValueError(tag)
        s = s.replace(tag, "<script>" + (diag / name).read_text() + "</script>")
    (out / "Recovery-Diagnostics.html").write_text(s)
    for f in (DATA, diag / "diagnostics.csv", ROOT / "cloud/dataset-card.md"):
        (out / ("README.md" if f.suffix == ".md" else f.name)).write_bytes(
            f.read_bytes()
        )


if __name__ == "__main__":
    package(Path(sys.argv[1]))
