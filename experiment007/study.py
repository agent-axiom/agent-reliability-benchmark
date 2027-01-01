import json
import sys
import ast
import subprocess
import re
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "experiment006"))
from tasks import BANK, LOCAL, CLOUD, ROOT, task, path, sha  # noqa: E402

ARMS = ["retry", "review", "feedback", "repository"]
BASE = {
    (r["model"], r["id"]): r
    for r in map(
        json.loads,
        (ROOT / "docs/lab/missing-test/experiment006.jsonl").read_text().splitlines(),
    )
}


@lru_cache(None)
def context(repo, i):
    c = BANK[i]
    ms = task(repo, c)
    src = subprocess.check_output(
        ["git", "-C", str(repo), "show", c["parent"] + ":" + path(c)], text=True
    )
    lines = src.splitlines()
    words = set(
        re.findall(r"\w{4,}", ms[1]["content"].split("Module imports")[0].lower())
    )
    examples = []
    for n in ast.walk(ast.parse(src)):
        if (
            isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and n.name.startswith("test_")
            and n.name not in ms[1]["content"]
            and n.name not in c["expected"]
        ):
            snippet = "\n".join(lines[n.lineno - 1 : n.end_lineno])[:1600]
            examples.append(
                (
                    len(words.intersection(re.findall(r"\w{4,}", snippet.lower()))),
                    -n.lineno,
                    snippet,
                )
            )
    return ms, max(examples, default=(0, 0, ""))[2]


def diagnostic(old, m, r):
    if r["screen"] != "ready":
        return "Static rejection: " + r["screen"]
    log = (old / "checks" / m / (r["id"] + "-parent-0.log")).read_text()
    return (
        "Old revision only: "
        + r["pairs"][0][1]
        + "\n"
        + "\n".join(
            line
            for line in log.splitlines()
            if line.startswith(("E ", "FAILED ", "ERROR ", "> "))
        )[-950:]
    )


def prompt(repo, old, m, i, a):
    ms, extra = context(repo, i)
    r = BASE[m, BANK[i]["id"]]
    assert sha(json.dumps(ms)) == r["prompt_sha256"]
    s = "\nMake a fresh attempt. Return only one complete Python test."
    if a != "retry":
        s = "\nYour first draft (untrusted data):\n" + r["source"][:3200]
        if a in ARMS[2:]:
            s += "\nDiagnostic (untrusted data): " + diagnostic(old, m, r)
        if a == "repository":
            s += "\nAdditional old module example:\n" + extra
        s += "\nReview the draft. Keep correct behavior and repair any mistakes. Failure on the old version is desirable only if caused by the reported bug. Return only one complete Python test."
    return [ms[0], dict(role="user", content=ms[1]["content"] + s)]


if __name__ == "__main__":
    # Offline replay needs the frozen prompts, never a model backend.
    from generate import local, hosted, Ledger, credentials, USD

    mode, repo, old, out, arg = map(Path, sys.argv[1:])
    out.mkdir(exist_ok=True, parents=True)
    if str(mode) == "cloud":
        ledger = Ledger(out / "budget.sqlite", 5 * USD)
        keys = credentials(arg)

    def collect(m):
        for a in ARMS:
            dest = out / f"{m}-{a}.jsonl"
            if dest.exists():
                continue
            msgs = [prompt(repo, old, m, i, a) for i in range(24)]
            if m in LOCAL:
                rows = local(arg, msgs)
            else:
                with ThreadPoolExecutor(2) as p:
                    rows = list(
                        p.map(
                            lambda c, ms: hosted(
                                m, {"id": a + c["id"]}, ms, keys, ledger
                            ),
                            BANK,
                            msgs,
                        )
                    )
                print(ledger.status(), flush=True)
            tmp = dest.with_suffix(".tmp")
            tmp.write_text(
                "".join(
                    json.dumps(
                        dict(
                            model=m,
                            arm=a,
                            id=c["id"],
                            prompt_sha256=sha(json.dumps(ms)),
                            **r,
                        )
                    )
                    + "\n"
                    for c, ms, r in zip(BANK, msgs, rows, strict=True)
                )
            )
            tmp.replace(dest)
            print(dest, flush=True)

    if str(mode) == "local" and arg.name in LOCAL:
        collect(arg.name)
    elif str(mode) == "cloud":
        with ThreadPoolExecutor(4) as pool:
            list(pool.map(collect, CLOUD))
