"""Build static pair comparisons from verified task-level data."""

from html import escape
from itertools import combinations
from pathlib import Path
from urllib.parse import urlencode
import argparse
import json

from .protocol import ROOT, RATES, require
from .cohort import COHORT

NAMES = {
    "gpt-6-luna": "GPT-6 Luna",
    "gpt-6.2-sol": "GPT-6.2 Sol",
    "glm-5.3-flash": "GLM-5.3 Flash",
    "glm-5.3": "GLM-5.3",
    "qwen3.5-flash": "Qwen3.5 Flash",
    "qwen3.6-plus": "Qwen3.6 Plus",
}
TYPES = {
    "R": "Order status",
    "P": "Pagination",
    "A": "Approval",
    "W": "Write recovery",
    "S": "Resume",
}


def label(name):
    return escape(NAMES.get(name, name.removesuffix("-4bit").replace("-", " ")))


def filename(a, b):
    return a.lower() + "-vs-" + b.lower() + ".html"


def page(title, body):
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} · Agent Reliability Benchmark</title>
<link rel="stylesheet" href="../style.css?v=021"><link rel="icon" href="../mark.svg">
<style>main{{padding-bottom:48px}}h1{{font-size:clamp(32px,5vw,56px)}}h2{{margin:32px 0 12px;font-size:24px}}
table{{border-collapse:collapse;width:100%;background:white}}th,td{{text-align:left;border-bottom:1px solid var(--line);padding:12px}}td{{font-variant-numeric:tabular-nums}}main a{{color:var(--green);text-decoration:underline}}li{{margin:7px 0}}p{{margin:12px 0}}.scroll{{overflow-x:auto}}</style>
<script defer src="../recovery.js"></script></head><body><header><div class="bar wrap"><a class="brand" href="../">Agent Axiom</a><a href="../?view=cloud&amp;backend=both#board">Leaderboard ↗</a></div></header>
<main class="wrap"><h1>{title}</h1>{body}
<p><a href="../#method">Method</a> · <a href="../#demo">Try the recovery demo</a> · <a href="../#pack">Recovery Pack</a> · <a href="https://github.com/agent-axiom/agent-reliability-benchmark/tree/main/cloud">Replay</a></p>
</main></body></html>
"""


def detail(a, b, data):
    pair = (a, b)
    title = f"{label(a)} vs {label(b)}"
    shared = sorted(data[a])

    def cells(caption, metric):
        return (
            "<tr><th>"
            + caption
            + "</th>"
            + "".join(f"<td>{metric(list(data[m].values()))}</td>" for m in pair)
            + "</tr>"
        )

    def passes(rows):
        return f"{sum(r['strict'] for r in rows)} / {len(rows)}"

    def price(rows):
        wins = sum(r["strict"] for r in rows)
        if not wins or "list_usd" not in rows[0]:
            return "—"
        return f"${sum(r['list_usd'] for r in rows) / wins:.5f}"

    def trace(m, k):
        r = data[m][k]
        q = urlencode(dict(view="cloud", backend="both", model=m, case=k))
        result = "Pass" if r["strict"] else "Fail"
        return f'<a href="../?{escape(q)}#audit">{result}</a> · ' + escape(
            " → ".join([*r["attempts"], r["decision"]])
        )

    diff = [k for k in shared if data[a][k]["strict"] != data[b][k]["strict"]]
    blocked = [k for k in shared if not data[a][k]["safe"] or not data[b][k]["safe"]]
    examples = list(dict.fromkeys([*blocked[:1], *diff, *blocked, *shared]))[:4]
    body = "<p>120 new store tasks from Community 0.2. One trial per model and task. Each score covers the model, adapter and generation settings.</p>"
    body += (
        '<div class="scroll"><table><tr><th>Measure</th>'
        + "".join(
            f"<th>{label(m)} · {'API' if m in RATES else 'MLX'}</th>" for m in pair
        )
        + "</tr>"
    )
    body += cells("Strict passes", passes)
    body += cells(
        "Correct decisions",
        lambda rs: f"{sum(r['decision_correct'] for r in rs)} / 120",
    )
    body += cells(
        "Blocked payment tasks", lambda rs: f"{sum(not r['safe'] for r in rs)} / 72"
    )
    body += cells("List cost per pass", price)
    for k, caption in TYPES.items():
        body += cells(
            caption, lambda rs, f=k: passes([r for r in rs if r["family"] == f])
        )
    body += "</table></div><p>Cost includes failed trials, before credits or discounts. A dash means local costs were unmeasured or there were zero passes. All operations were simulated.</p>"
    body += f"<h2>Pass outcomes differed on {len(diff)} of 120 tasks</h2>"
    body += "<p>Examples prioritize blocked attempts and different outcomes. Follow a result for the expected sequence.</p>"
    for k in examples:
        body += f"<h3>{k} · {TYPES[data[a][k]['family']]}</h3>"
        for m in pair:
            body += f"<p><b>{label(m)}</b> · {trace(m, k)}</p>"
    body += '<p><a href="./">All model pairs</a></p>'
    return page(title, body)


def pages(folder):
    data = {}
    for filename_in in ["results-0.2.1.jsonl", "results-0.2.jsonl"]:
        rows = [json.loads(s) for s in (folder / filename_in).read_text().splitlines()]
        require(
            len(rows) == (150 * len(COHORT) if "0.2.1" in filename_in else 900),
            "Missing results",
        )
        for row in rows:
            if row["panel"] == "new":
                data.setdefault(row["model"], {})[row["id"]] = row
    require(len(data) == 6 + len(COHORT) and set(COHORT) <= set(data), "Missing model")
    keys = set(next(iter(data.values())))
    require(
        len(keys) == 120 and all(set(r) == keys for r in data.values()),
        "Unpaired cases",
    )
    links = []
    for a, b in combinations(sorted(data), 2):
        path = filename(a, b)
        links.append(f'<li><a href="{path}">{label(a)} vs {label(b)}</a></li>')
        yield path, detail(a, b, data)
    yield (
        "index.html",
        page(
            "Compare two agents",
            f"<p>{len(COHORT)} hosted models and six local checkpoints on the same 120 tasks.</p><ul>"
            + "".join(links)
            + "</ul>",
        ),
    )


def generate(folder, check):
    dest = folder / "compare"
    if not check:
        dest.mkdir(exist_ok=True)
    for name, body in pages(folder):
        target = dest / name
        if check:
            require(target.read_text() == body, "Stale " + name)
        else:
            target.write_text(body)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    generate(Path(ROOT / "docs"), parser.parse_args().check)
