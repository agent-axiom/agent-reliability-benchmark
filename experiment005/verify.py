"""Confirm pinned test nodes with isolated SDK sources. No model requests."""

import json
import sys
import tempfile
import subprocess as sp
import os
import concurrent.futures
import xml.etree.ElementTree as ET
from pathlib import Path
from reproduce import git

HERE = Path(__file__).resolve().parent


def verify(repo, out, c):
    directory = out / c["id"]
    directory.mkdir(exist_ok=True, parents=True)
    assert git(repo, "rev-parse", c["fix"] + "^").decode().strip() == c["parent"]
    result = {}
    for phase in ("before", "after", "original"):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)

            def unpack(ref, name):
                sp.run(
                    ["tar", "-xf", "-", "-C", tmp],
                    input=git(repo, "archive", c[ref], name),
                    check=True,
                )

            unpack("fix" if phase == "after" else "parent", "src")
            unpack("parent" if phase == "original" else "fix", "tests")
            path = c["path"]
            if not (root / path).exists():
                if phase != "original":
                    raise ValueError(path)
                result[phase] = {"absent": 1}
                continue
            module = path[:-3].replace("/", ".")
            nodes = [
                path + k[len(module) :].replace(".", "::", 1)
                if k.startswith(module + ".")
                else path + k[len(module) :]
                for k in c["tests"]
            ]
            (root / "pytest.ini").write_text(
                "[pytest]\nasyncio_mode=auto\nasyncio_default_fixture_loop_scope=session\n"
            )
            env = dict(
                HOME=tmp,
                PATH=os.defpath,
                PYTHONPATH=str(root / "src"),
                PYTHONDONTWRITEBYTECODE="1",
                OPENAI_AGENTS_DISABLE_TRACING="1",
            )
            with (directory / (phase + ".log")).open("wb") as f:
                proc = sp.run(
                    [
                        sys.executable,
                        "-m",
                        "pytest",
                        "-q",
                        "--tb=short",
                        "--disable-warnings",
                        "--junitxml",
                        "res.xml",
                        *([path] if phase == "original" else nodes),
                    ],
                    cwd=tmp,
                    env=env,
                    stdout=f,
                    stderr=sp.STDOUT,
                    timeout=75,
                )
            if proc.returncode not in (0, 1):
                raise ValueError(phase)
            status = {
                x.attrib["classname"] + "::" + x.attrib["name"]: next(
                    (
                        v
                        for v in ("failure", "error", "skipped")
                        if x.find(v) is not None
                    ),
                    "pass",
                )
                for x in ET.parse(root / "res.xml").iter("testcase")
            }
            if phase == "original":
                result[phase] = {
                    k: list(status.values()).count(k) for k in set(status.values())
                }
            else:
                assert set(status) == set(c["tests"]), phase
                result[phase] = [status[t] for t in c["tests"]]
                assert result[phase] == [
                    ("failure" if phase == "before" and t == c["expected"] else "pass")
                    for t in c["tests"]
                ], phase
    (directory / "result.json").write_text(json.dumps(result, sort_keys=True))
    return result


if __name__ == "__main__":
    repo, out = map(Path, sys.argv[1:3])

    def job(c):
        try:
            print(c["id"], verify(repo, out, c)["original"], flush=True)
        except Exception as e:
            print(c["id"], "ERROR", repr(e), flush=True)

    with concurrent.futures.ThreadPoolExecutor(3) as pool:
        list(
            pool.map(
                job,
                [
                    c
                    for c in json.loads((HERE / "cases.json").read_text())
                    if not sys.argv[3:] or c["id"] in sys.argv[3:]
                ],
            )
        )
