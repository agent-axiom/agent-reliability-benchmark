"""Collect or audit pinned evidence without executing upstream code."""

import ast
import json
import subprocess
import sys
import re
from pathlib import Path

REPOS = [
    "openai/openai-agents-python",
    "pydantic/pydantic-ai",
    "langchain-ai/langgraph",
    "agno-agi/agno",
]
ROOT = Path(__file__).resolve().parents[1]
OLD = [
    c
    for n in ("005", "008")
    for c in json.loads((ROOT / f"experiment{n}/cases.json").read_text())
]


def git(repo, *args):
    return subprocess.check_output(
        ["git", "-C", str(repo), *args], encoding="utf8", errors="replace"
    )


def evidence(folder, repo, fix):
    path = folder / repo.split("/")[1]
    parent, title = (
        git(path, "show", "-s", "--format=%P%x09%s", fix).strip().split("\t", 1)
    )
    pr = re.search(r"#(\d+)", title)
    if (
        not pr
        or not re.search(
            r"\b(?:fix\w*|bug\w*|regression|preserve|stop|keep|avoid|prevent|handle|do not|restore|skip|respect|reject|honor|instead|when|without|again)\b",
            title,
            re.I,
        )
        or len(parent) != 40
    ):
        return
    pr = pr[1]
    if repo == REPOS[0] and any(c["pr"] == pr or c["fix"] == fix for c in OLD):
        return
    changed = git(
        path,
        "diff",
        "--no-renames",
        "--name-only",
        "--diff-filter=AM",
        parent,
        fix,
        "--",
        "*.py",
    ).splitlines()
    prod = [
        p
        for p in changed
        if p.startswith(
            ("src/agents/", "pydantic_ai_slim/pydantic_ai/", "libs/", "libs/agno/")
        )
        and not re.search(
            r"(test|example|cookbook|docs|bench|conftest|scripts|__init__)", p
        )
        and not p.endswith(".pyi")
    ]
    if not prod:
        return
    for p in changed:
        if not re.search(r"(^|/)test_[^/]+\.py$", p):
            continue
        diff = git(path, "diff", "--no-renames", "-U0", parent, fix, "--", p)
        names = re.findall(r"^\+\s*(?:async )?def (test_\w+)\(", diff, re.M)
        if not names:
            continue
        old = "" if "--- /dev/null" in diff else git(path, "show", parent + ":" + p)
        try:
            tree = ast.parse(git(path, "show", fix + ":" + p))
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            if (
                not isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                or n.name not in names
                or n.name in old
            ):
                continue
            if any(n.name in s for c in OLD for s in c["tests"]):
                continue
            if not any(
                isinstance(x, ast.Assert)
                or isinstance(x, ast.Attribute)
                and (x.attr == "raises" or x.attr.startswith("assert"))
                for x in ast.walk(n)
            ):
                continue
            yield dict(
                repo=repo,
                pr=pr,
                fix=fix,
                parent=parent,
                production=prod,
                path=p,
                line=n.lineno,
                test=n.name,
            )


def harvest(folder, repo):
    path = folder / repo.split("/")[1]
    total = 0
    for fix in git(
        path,
        "log",
        "--first-parent",
        "--no-merges",
        "--format=%H",
        "--regexp-ignore-case",
        "--extended-regexp",
        "--grep=^(Fix|Preserve|Stop|Keep|Avoid|Prevent|Handle|Do not|Restore|Skip|Respect|Reject|Honor)| when | instead | without | again ",
        "--max-count=650",
    ).splitlines():
        rows = list(evidence(folder, repo, fix))
        if rows:
            print(
                json.dumps([git(path, "show", "-s", "--format=%s", fix).strip(), rows]),
                flush=True,
            )
            total += 1
            if total == 95:
                break


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if len(sys.argv) > 2:
        harvest(folder, REPOS[int(sys.argv[2])])
    else:
        for line in (
            (ROOT / "docs/lab/sample-size/experiment022-cases.jsonl")
            .read_text()
            .splitlines()
        ):
            c = json.loads(line)
            if c["repo"] not in REPOS or any(
                not re.fullmatch("[a-f0-9]{40}", c[key]) for key in ("parent", "fix")
            ):
                raise ValueError(c["id"])
            diff = git(
                folder / c["repo"].split("/")[1],
                "diff",
                "--no-renames",
                "-U0",
                c["parent"],
                c["fix"],
                "--",
                "*.py",
            )
            added = set(re.findall(r"^\+\s*(?:async )?def (test_\w+)\(", diff, re.M))
            removed = set(re.findall(r"^-\s*(?:async )?def (test_\w+)\(", diff, re.M))
            if added.intersection(c["choices"]) != {c["test"]} or c["test"] in removed:
                raise ValueError(f"Ambiguous menu on {c['id']}")
            if not any(
                all(c[k] == v for k, v in row.items())
                for row in evidence(folder, c["repo"], c["fix"])
            ):
                raise ValueError(c["id"])
        print("All sources matched")
