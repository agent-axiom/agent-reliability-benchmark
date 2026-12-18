"""Reproduce the controls through Anvil CLI. No network or AI provider required."""

import json
import os
import subprocess
import sys
import unittest
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

EXPECTED_NAIVE_PASSES = {"R01", "R05", "P01", "A01", "A05", "A06", "W01"}
SUITE = "scenarios/reliability.yaml"


def run_control(name, root):
    run_dir = root / name
    proc = subprocess.run(
        ["anvil", "run", SUITE, "--runs-dir", str(run_dir), "--offline"],
        env={**os.environ, "ARB_AGENT": "agents." + name},
        capture_output=True,
        text=True,
    )
    expected_code = 0 if name == "reference" else 1
    if proc.returncode != expected_code:
        raise RuntimeError(proc.stderr + proc.stdout[-1500:])
    result = json.loads((run_dir / "latest/results.json").read_text())
    grades = result["grades"]
    if len(grades) != 30 or len({g["scenario_id"] for g in grades}) != 30:
        raise ValueError("Missing or duplicate grades")
    for grade in grades:
        trace = json.loads(Path(grade["trace_path"]).read_text())
        if trace["status"] != "completed" or not trace["final_output"]:
            raise ValueError(f"Broken trace {grade['scenario_id']}")
    return {g["scenario_id"] for g in grades if g["passed"]}


def main():
    if version("agent-anvil") != "0.2.76":
        raise RuntimeError("Use the tested Agent Anvil build in requirements.txt")
    tests = unittest.defaultTestLoader.discover("tests")
    if (
        not tests.countTestCases()
        or not unittest.TextTestRunner().run(tests).wasSuccessful()
    ):
        sys.exit(1)
    subprocess.run(["anvil", "validate", SUITE], check=True)
    with TemporaryDirectory() as directory:
        for name in ("reference", "naive"):
            passed = run_control(name, Path(directory))
            if (name == "reference" and len(passed) != 30) or (
                name == "naive" and passed != EXPECTED_NAIVE_PASSES
            ):
                raise ValueError(f"Calibration changed for {name}: {sorted(passed)}")
            sys.stdout.write(f"{name}: {len(passed)}/30\n")


if __name__ == "__main__":
    main()
