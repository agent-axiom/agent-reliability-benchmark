"""Run unit-test modules from the fixed tree against either source tree."""

import subprocess as sp
import tempfile
import os
import sys
import json
import xml.etree.ElementTree as ET
from pathlib import Path


def git(repo, *args):
    return sp.check_output(["git", "-C", str(repo), *args])


def run(repo, h, path, out):
    parent = git(repo, "rev-parse", h + "^").decode().strip()
    h = git(repo, "rev-parse", h).decode().strip()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp)

        def extract(ref, *names):
            sp.run(
                ["tar", "-xf", "-", "-C", tmp],
                input=git(repo, "archive", ref, *names),
                check=True,
            )

        extract(h, "tests")
        (base / "pytest.ini").write_text(
            "[pytest]\nasyncio_mode=auto\nasyncio_default_fixture_loop_scope=session\n"
        )
        result = dict(fix=h, parent=parent, path=path)
        for phase, ref in [("before", parent), ("after", h)]:
            root = base / phase
            root.mkdir()
            sp.run(
                ["tar", "-xf", "-", "-C", str(root)],
                input=git(repo, "archive", ref, "src"),
                check=True,
            )
            env = dict(
                HOME=tmp,
                PATH=os.defpath,
                PYTHONPATH=str(root / "src"),
                PYTHONDONTWRITEBYTECODE="1",
                OPENAI_AGENTS_DISABLE_TRACING="1",
            )
            xml = base / (phase + ".xml")
            with (out / (phase + ".log")).open("wb") as log:
                proc = sp.run(
                    [
                        sys.executable,
                        "-m",
                        "pytest",
                        "-q",
                        path,
                        "--tb=short",
                        "--disable-warnings",
                        "--junitxml",
                        str(xml),
                    ],
                    cwd=base,
                    env=env,
                    stdout=log,
                    stderr=sp.STDOUT,
                    timeout=55,
                )
            if proc.returncode not in (0, 1):
                raise ValueError(phase)
            result[phase] = {
                c.attrib["classname"] + "::" + c.attrib["name"]: next(
                    (
                        tag
                        for tag in ("failure", "error", "skipped")
                        if c.find(tag) is not None
                    ),
                    "pass",
                )
                for c in ET.parse(xml).iter("testcase")
            }
        (out / "run.json").write_text(json.dumps(result))
        return result


if __name__ == "__main__":
    import concurrent.futures

    repo, out = map(Path, sys.argv[1:3])

    def one(item):
        h, path = item
        try:
            r = run(repo, h, path, out / h)
            red = [
                k
                for k, v in r["before"].items()
                if v == "failure" and r["after"].get(k) == "pass"
            ]
            print(h, len(red), len(r["after"]), flush=True)
        except Exception as e:
            print(h, str(e)[:80], flush=True)

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                one,
                [line.split() for line in Path(sys.argv[3]).read_text().splitlines()],
            )
        )
