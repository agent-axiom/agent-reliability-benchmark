"""Source filtering and paired Docker runs. Never import model code here."""

import ast
import sys
import subprocess as sp
import json
import re
import time
import uuid
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from tasks import MODELS, BANK, path, sha


def clean(raw):
    blocks = re.findall(r"```(?:python|py)?[ \t]*\n(.*?)```", raw, re.S | re.I)
    return (blocks[0] if blocks else raw).strip()


def screen(text):
    if not text:
        return "empty"
    try:
        t = ast.parse(text)
        compile(t, "candidate", "exec")
    except (ValueError, SyntaxError, RecursionError):
        return "syntax"
    fs = [x for x in t.body if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef))]
    if len(fs) != 1 or fs[0].name != "test_regression" or len(fs[0].decorator_list) > 1:
        return "shape"
    if (
        fs[0].decorator_list
        and ast.unparse(fs[0].decorator_list[0]) != "pytest.mark.asyncio"
    ):
        return "shape"
    if any(
        not isinstance(
            x, (ast.Import, ast.ImportFrom, ast.FunctionDef, ast.AsyncFunctionDef)
        )
        for x in t.body
    ):
        return "shape"
    if not any(isinstance(x, ast.Assert) for x in ast.walk(t)):
        return "assertion"
    for n in ast.walk(t):
        if isinstance(n, (ast.Import, ast.ImportFrom)):
            roots = (
                [n.module or ""]
                if isinstance(n, ast.ImportFrom)
                else [a.name for a in n.names]
            )
            if any(
                r.split(".")[0]
                not in (
                    "agents",
                    "pytest",
                    "asyncio",
                    "unittest",
                    "tests",
                    "pydantic",
                    "typing",
                    "types",
                    "collections",
                    "json",
                    "httpx",
                    "openai",
                    "dataclasses",
                    "contextlib",
                    "datetime",
                    "copy",
                    "re",
                )
                for r in roots
            ):
                return "policy"
        if isinstance(n, ast.Name) and n.id in (
            "exec",
            "eval",
            "open",
            "compile",
            "__import__",
            "globals",
            "locals",
            "vars",
            "input",
            "breakpoint",
            "os",
            "sys",
            "subprocess",
            "inspect",
            "socket",
            "pathlib",
            "importlib",
        ):
            return "policy"
        if isinstance(n, ast.Attribute) and (
            n.attr.startswith("__")
            or n.attr
            in (
                "skip",
                "xfail",
                "exit",
                "system",
                "popen",
                "read_text",
                "read_bytes",
                "write_text",
                "write_bytes",
                "create_subprocess_exec",
                "create_subprocess_shell",
                "getsource",
            )
        ):
            return "policy"
    return "ready"


# Trusted launcher inside a disposable container. Parent tests for both runs.
LAUNCHER = """
import os,sys,json,shutil,subprocess as sp,xml.etree.ElementTree as ET
from pathlib import Path
os.chdir('/tmp')
shutil.copytree('/fixtures','tests')
p=Path(sys.argv[1])
with p.open('a') as f:f.write('\\n\\n'+sys.stdin.read()+'\\n')
Path('pytest.ini').write_text('[pytest]\\nasyncio_mode=auto\\nasyncio_default_fixture_loop_scope=session\\n')
try:
 r=sp.run([sys.executable,'-m','pytest','-p','pytest_asyncio.plugin','-p','pytest_mock','-p','no:cacheprovider','--disable-warnings','-q','--tb=short','--junitxml=/tmp/result.xml',str(p)+sys.argv[2]],stdout=sp.PIPE,stderr=sp.STDOUT,timeout=18)
 output=r.stdout.decode(errors='replace')
 nodes=list(ET.parse('result.xml').iter('testcase')) if Path('result.xml').exists() else []
 status='collection'
 if len(nodes)==1 and nodes[0].get('name')==sys.argv[2].split('::')[-1]:
  node=nodes[0]
  if node.find('error') is not None:status='error'
  elif node.find('skipped') is not None:status='skip'
  elif node.find('failure') is not None and r.returncode==1:status='fail'
  elif r.returncode==0:status='pass'
 print(json.dumps([status,output[-6000:]]))
except sp.TimeoutExpired:print(json.dumps(['timeout','']))
"""


def prepare(repo, root, c):
    d = root / c["id"]
    for label, ref, folder in [
        ("fixtures", "parent", "tests"),
        ("control", "fix", "tests"),
        ("parent", "parent", "src"),
        ("fix", "fix", "src"),
    ]:
        dest = d / label
        if (dest / ".ready").exists():
            continue
        dest.mkdir(parents=True, exist_ok=True)
        data = sp.check_output(["git", "-C", str(repo), "archive", c[ref], folder])
        sp.run(["tar", "-xf", "-", "-C", str(dest)], input=data, check=True)
        (dest / ".ready").touch()
    return d.resolve()


def run(d, c, rev, text, control=False):
    filename = c["path"] if control else path(c)
    node = "::test_regression"
    if control:
        node = (
            c["expected"][len(filename[:-3]) :].replace(".", "::", 1)
            if c["expected"][len(filename[:-3])] == "."
            else c["expected"][len(filename[:-3]) :]
        )

    name = "anvil006-" + uuid.uuid4().hex
    cmd = [
        "docker",
        "run",
        "--rm",
        "-i",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--user",
        "65534:65534",
        "--pids-limit=64",
        "--memory=768m",
        "--cpus=1",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--tmpfs",
        "/tmp:rw,noexec,nosuid,nodev,size=100m,mode=1777",
        "-v",
        str(d / rev / "src") + ":/work/src:ro",
        "-v",
        str(d / ("control/tests" if control else "fixtures/tests")) + ":/fixtures:ro",
        "anvil-exp006:local",
        "python",
        "-c",
        LAUNCHER,
        filename,
        node,
    ]
    try:
        p = sp.run(cmd, input=text, text=True, capture_output=True, timeout=45)
        if p.returncode:
            raise RuntimeError(p.stderr[:300] or p.stdout[-300:])
        return json.loads(p.stdout)
    except sp.TimeoutExpired:
        sp.run(["docker", "rm", "-f", name], capture_output=True)
        return ["timeout", ""]


def evaluate(folder, c, m, row):
    dest = folder / "checks" / m
    dest.mkdir(parents=True, exist_ok=True)
    f = dest / (c["id"] + ".json")
    code = clean(row["source"])
    if f.exists():
        assert json.loads(f.read_text())["digest"] == sha(code)
        return
    state = screen(code)
    pairs = []
    if state == "ready":
        for i in range(5):
            pair = []
            for rev in ("fix", "parent"):
                status, log = run((folder / "trees" / c["id"]).resolve(), c, rev, code)
                (dest / f"{c['id']}-{rev}-{i}.log").write_text(log)
                pair.append(status)
            pairs.append(pair)
            if pair != ["pass", "fail"]:
                break
    f.write_text(json.dumps(dict(screen=state, digest=sha(code), pairs=pairs)))
    print(m, c["id"], state, pairs[:1], len(pairs), flush=True)


if __name__ == "__main__":
    repo, folder = map(Path, sys.argv[1:3])
    for c in BANK:
        prepare(repo, folder / "trees", c)
    if "prepare" in sys.argv:
        sys.exit()
    if "smoke" in sys.argv:
        for i in [0, 9]:
            print(
                run(
                    (folder / "trees" / BANK[i]["id"]).resolve(),
                    BANK[i],
                    "parent",
                    "def test_regression():\n    assert 1 == 1",
                )
            )
        sys.exit()

    def jobs():
        seen = set()
        while len(seen) < 10:
            for m in MODELS:
                file = folder / "runs" / (m + ".jsonl")
                if m in seen or not file.exists():
                    continue
                lines = file.read_text().splitlines()
                if len(lines) != 24:
                    continue
                seen.add(m)
                for c, line in zip(BANK, lines):
                    row = json.loads(line)
                    assert row["model"] == m and row["id"] == c["id"]
                    yield c, m, row
            if len(seen) < 10:
                if "--watch" not in sys.argv:
                    raise ValueError(
                        "Missing or incomplete submissions for "
                        + ", ".join(sorted(set(MODELS) - seen))
                    )
                time.sleep(3)

    with ThreadPoolExecutor(4) as pool:
        futures = []
        for job in jobs():
            futures.append(pool.submit(evaluate, folder, *job))
            for f in futures:
                if f.done():
                    f.result()
        for f in futures:
            f.result()
