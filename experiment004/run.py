"""Reuse the exact Chaos Lab cloud and MLX drivers with this episode contract."""

import runpy
import sys
from pathlib import Path
import lab

if __name__ == "__main__":
    driver = sys.argv.pop(1)
    if driver not in ("hosted", "local") or lab.Episode.__module__ != "lab":
        raise ValueError(driver)
    runpy.run_path(
        str(Path(__file__).resolve().parents[1] / "chaos" / (driver + ".py")),
        run_name="__main__",
    )
