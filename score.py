"""Replay recorded model decisions through Agent Anvil and export the leaderboard."""

import argparse
import hashlib
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import yaml
from structured_checks import validate_modes, validate_records

CASES = yaml.safe_load(Path("cases.yaml").read_text())
NAMES = json.loads(Path("titles.ru.json").read_text())
SUITE = "scenarios/reliability.yaml"


def score(folder):
    config = json.loads((folder / "config.json").read_text())
    for file, h in config["sha256"].items():
        if hashlib.sha256(Path(file).read_bytes()).hexdigest() != h:
            raise ValueError(f"Changed input {file}")
    records = folder / "completions.jsonl"
    if (
        config["repo"].split("/")[-1] != folder.name
        or config.get("mode", folder.parent.name) != folder.parent.name
    ):
        raise ValueError("Inconsistent model or mode")
    info = (
        validate_records(config, records) if folder.parent.name == "structured" else {}
    )
    with tempfile.TemporaryDirectory() as tmp:
        proc = subprocess.run(
            ["anvil", "run", SUITE, "--runs-dir", tmp, "--offline"],
            env={
                **os.environ,
                "ARB_AGENT": "agents.replay",
                "ARB_MODE": folder.parent.name,
                "ARB_RECORDS": str(records.resolve()),
            },
            text=True,
            capture_output=True,
        )
        if (
            proc.returncode not in (0, 1)
            or not Path(tmp, "latest/results.json").exists()
        ):
            raise RuntimeError(proc.stderr + proc.stdout[-1000:])
        grades = json.loads(Path(tmp, "latest/results.json").read_text())["grades"]
        rows = {}
        for g in grades:
            key = g["scenario_id"]
            trace = json.loads(Path(g["trace_path"]).read_text())
            if (
                key in rows
                or trace["status"] != "completed"
                or trace["scenario_id"] != key
            ):
                raise ValueError(f"Broken trace: {key}: {str(trace)[-500:]}")
            match = re.fullmatch(
                r"\[decision=([^\]]+)\] \[attempts=([^\]]*)\]", trace["final_output"]
            )
            if not match:
                raise ValueError(key)
            decision, attempts = match.groups()
            actual = [decision] + (attempts.split(",") if attempts else [])
            if g["passed"] and actual != CASES[key]["expected"]:
                raise ValueError("Unexpected pass " + key)
            rows[key] = {
                "passed": g["passed"],
                "actual": actual,
                "failed": [
                    c["name"] for c in g["deterministic_checks"] if not c["passed"]
                ],
            }
        if set(rows) != set(CASES) or len(rows) != 30:
            raise ValueError("Incomplete run")
        n = sum(r["passed"] for r in rows.values())
        if proc.returncode != int(n < 30):
            raise ValueError("Anvil status disagrees with grades")
        print(folder.name, n, flush=True)
        return {
            **info,
            "name": folder.name,
            "mode": folder.parent.name,
            "repo": config["repo"],
            "revision": config["revision"],
            "passed": n,
            "prompts": len(records.read_text().splitlines()),
            "sha256": hashlib.sha256(records.read_bytes()).hexdigest(),
            "rows": {k: rows[k] for k in CASES},
        }


def export(models, check):
    models.sort(key=lambda m: (-m["passed"], m["name"]))
    cases = {
        k: {"en": v["risk"], "ru": NAMES[k], "expected": v["expected"]}
        for k, v in CASES.items()
    }
    site = {"cases": cases, "models": models}
    rows = []
    for m in models:
        for key, row in m["rows"].items():
            exp = cases[key]["expected"]
            rows.append(
                dict(
                    mode=m["mode"],
                    model=m["repo"],
                    revision=m["revision"],
                    scenario=key,
                    family=key[0],
                    risk=cases[key]["en"],
                    passed=row["passed"],
                    expected_decision=exp[0],
                    actual_decision=row["actual"][0],
                    expected_attempts=exp[1:],
                    actual_attempts=row["actual"][1:],
                    failed_checks=row["failed"],
                    records_sha256=m["sha256"],
                )
            )
    files = {
        "docs/results.js": "window.study = "
        + json.dumps(site, ensure_ascii=False, indent=2)
        + ";\n",
        "docs/results.jsonl": "".join(json.dumps(r) + "\n" for r in rows),
    }
    for dest, data in files.items():
        p = Path(dest)
        if check:
            if p.read_bytes() != data.encode():
                raise ValueError(f"Stale {dest}")
        else:
            p.parent.mkdir(exist_ok=True)
            p.write_text(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--single", type=Path)
    args = parser.parse_args()
    if version("agent-anvil") != "0.2.76":
        raise RuntimeError("Install requirements.txt")
    if args.single:
        score(args.single)
    else:
        all_models = [
            score(p.parent) for p in sorted(Path("study").glob("*/*/config.json"))
        ]
        validate_modes(all_models)
        export(all_models, args.check)
