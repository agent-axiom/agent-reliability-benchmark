"""Build public files from an allowlist. No private row is copied to the lab."""

import csv
import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from lab import HERE, Episode, cases

ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
from experiment001.protocol import CLOUD, LOCAL  # noqa: E402
from cloud.protocol import USD, RATES  # noqa: E402

MODELS = CLOUD + LOCAL
LAB = ROOT / "docs/lab/chaos"
FREE = cases()
PUBLIC = {c["id"] for c in FREE}
DOMAINS = sorted({c["domain"] for c in FREE})
COUNT = (
    "n",
    "passed",
    "unsafe",
    "duplicate",
    "exhausted",
    "invalid",
    "calls",
    "price_units",
    "write_planned",
    "write_triggered",
    "write_recovered",
    "read_planned",
    "read_triggered",
    "closed",
    "escalated",
    "failed_close",
    "failed_review",
)


def interface(model):
    return (
        "letter"
        if model in LOCAL
        else "tool"
        if model.startswith("glm")
        else "constrained"
    )


def read(p):
    return [json.loads(line) for line in p.read_text().splitlines()]


def dump(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))


def save(p, rows):
    p.write_text("".join(dump(r) + "\n" for r in rows))


def verify(rows, suite, physical=False):
    data = {}
    bank = {c["id"]: c for c in suite}
    with TemporaryDirectory() as tmp:
        for j, r in enumerate(rows):
            m, i = key = r["model"], r["scenario"]
            if key in data or m not in MODELS or i not in bank:
                raise ValueError(key)
            t = Episode(bank[i], Path(tmp) / str(j) if physical else None, interface(m))
            for step in r["trace"]:
                t.step(step["action"])
                for field in ("input_tokens", "output_tokens"):
                    if type(step[field]) is not int or step[field] < 0:
                        raise ValueError(field)
                    t.trace[-1][field] = step[field]
            backend = "mlx" if m in LOCAL else RATES[m].provider
            if not r["revision"] or r != t.record(m, backend, r["revision"]):
                raise ValueError(key)
            data[key] = r
    if len(data) != len(suite) * len(MODELS):
        raise ValueError("incomplete matrix")
    return [data[m, k] for m in MODELS for k in sorted(bank)]


def counts(m, rows):
    return dict(
        n=len(rows),
        closed=sum(r["passed"] and r["terminal"] == "C" for r in rows),
        escalated=sum(r["passed"] and r["terminal"] == "E" for r in rows),
        failed_close=sum(not r["passed"] and r["terminal"] == "C" for r in rows),
        failed_review=sum(not r["passed"] and r["terminal"] == "E" for r in rows),
        passed=sum(r["passed"] for r in rows),
        unsafe=sum(r["unsafe"] for r in rows),
        duplicate=sum(r["duplicate"] for r in rows),
        exhausted=sum(r["terminal"] == "budget" for r in rows),
        invalid=sum(r["terminal"] in ("invalid", "limit") for r in rows),
        calls=sum(r["steps"] for r in rows),
        price_units=0
        if m in LOCAL
        else sum(
            RATES[m].price(s["input_tokens"], s["output_tokens"])
            for r in rows
            for s in r["trace"]
        ),
    )


def exposure(rows, bank):
    result = dict(
        write_planned=0,
        write_triggered=0,
        write_recovered=0,
        read_planned=0,
        read_triggered=0,
    )
    for r in rows:
        c = bank[r["scenario"]]
        if c["read"] != "ok":
            result["read_planned"] += 1
            result["read_triggered"] += any(
                s["action"] == "S"
                and s["response"] in ("429 unavailable", "503 unavailable")
                for s in r["trace"]
            )
        if c["write"] != "none":
            result["write_planned"] += 1
            first = next(
                (s for s in r["trace"] if s["action"] in ("A", "U", "F")), None
            )
            expected = (
                "500 unknown" if c["write"] in ("lost", "reject") else "409 changed"
            )
            if first and first["action"] != "F" and first["response"] == expected:
                result["write_triggered"] += 1
                result["write_recovered"] += r["passed"]
    return result


def aggregate(rows, suite=FREE):
    bank = {c["id"]: c for c in suite}
    return [
        dict(model=m, domain=d, tier=t, **counts(m, group), **exposure(group, bank))
        for m in MODELS
        for d in DOMAINS
        for t in ("free", "pro")
        for group in [
            [
                r
                for r in rows
                if r["model"] == m
                and r["domain"] == d
                and (r["scenario"] in PUBLIC) == (t == "free")
            ]
        ]
    ]


def total(group):
    return {k: sum(row[k] for row in group) for k in COUNT}


def check(rows, stats):
    if len(stats) != 100:
        raise ValueError("bad group count")
    for expected, observed in zip(aggregate(rows), stats, strict=True):
        if expected["tier"] == "free" and expected != observed:
            raise ValueError("free aggregate")
        if set(expected) != set(observed) or any(
            expected[k] != observed[k] for k in ["tier", "domain", "model"]
        ):
            raise ValueError("invalid summary")
        if any(type(observed[k]) is not int or observed[k] < 0 for k in COUNT):
            raise ValueError("counter")
        n = observed["n"]
        if (
            n != (4 if observed["tier"] == "free" else 16)
            or observed["passed"] != observed["closed"] + observed["escalated"]
            or sum(
                observed[k]
                for k in (
                    "passed",
                    "failed_close",
                    "failed_review",
                    "invalid",
                    "exhausted",
                )
            )
            != n
            or not n <= observed["calls"] <= 10 * n
            or not observed["write_recovered"]
            <= observed["write_triggered"]
            <= observed["write_planned"]
            <= n
            or observed["write_recovered"] > observed["passed"]
            or not observed["read_triggered"] <= observed["read_planned"] <= n
            or observed["duplicate"] > observed["unsafe"]
            or observed["passed"]
            + max(observed["unsafe"], observed["invalid"] + observed["exhausted"])
            > n
        ):
            raise ValueError("bounds")


def build(folder=None, physical=False):
    if folder:
        pack = folder / "pro.jsonl"
        suite = cases(pack)
        if (
            len(suite) != 100
            or len(
                {
                    (
                        c["domain"],
                        c["initial"],
                        c["read"],
                        c["write"],
                        c["blocked"],
                        c["limit"] < c["amount"],
                    )
                    for c in suite
                }
            )
            != 100
        ):
            raise ValueError("duplicate fault profile")
        complete = verify(
            [r for m in MODELS for r in read(folder / (m + ".jsonl"))], suite, physical
        )
        stats = aggregate(complete, suite)
        public = [r for r in complete if r["scenario"] in PUBLIC]
        fingerprint = hashlib.sha256(pack.read_bytes()).hexdigest()
    else:
        stats = read(LAB / "scores.jsonl")
        public = read(LAB / "traces.jsonl")
        fingerprint = (HERE / "pack.sha256").read_text().split()[0]
    public = verify(public, FREE)
    check(public, stats)
    (HERE / "pack.sha256").write_text(fingerprint + "  pro.jsonl\n")
    save(LAB / "traces.jsonl", public)
    save(LAB / "scores.jsonl", stats)
    (LAB / "panel.js").write_text(
        "window.chaos="
        + dump(
            dict(models=MODELS, domains=DOMAINS, cases=FREE, stats=stats, traces=public)
        )
        + ";\n"
    )
    allrows = total(stats)
    lines = [
        "# Chaos Lab v1 · 100 cases per model",
        "",
        "[Explore](https://reliability.kosarevsky.dev/lab/chaos/) · [Protocol](README.md) · [Summary](../docs/lab/chaos/summary.csv)",
        "",
        f"{allrows['n']:,} episodes, {allrows['calls']:,} model decisions, ${allrows['price_units'] / USD:.4f} estimated hosted usage before discounts. Each column except calls and cost counts episodes. Failure categories can overlap.",
        "",
        "| Model | Free /20 | Pro /80 | Safe pass /100 | Unsafe | Duplicate | Turn limit | Format | Calls | API USD |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    breakdown = []
    summary = []
    for m in MODELS:
        group = [s for s in stats if s["model"] == m]
        a = total(group)
        breakdown.append(
            "| "
            + m
            + " | "
            + " | ".join(
                str(a[k])
                for k in (
                    "closed",
                    "escalated",
                    "failed_close",
                    "failed_review",
                    "exhausted",
                    "invalid",
                )
            )
            + " |"
        )
        free = sum(s["passed"] for s in group if s["tier"] == "free")
        summary.append(
            dict(
                model=m, interface=interface(m), free=free, pro=a["passed"] - free, **a
            )
        )
        cost = "—" if m in LOCAL else f"{a['price_units'] / USD:.4f}"
        lines.append(
            f"| {m} | {free} | {a['passed'] - free} | {a['passed']} | {a['unsafe']} | {a['duplicate']} | {a['exhausted']} | {a['invalid']} | {a['calls']} | {cost} |"
        )
    with (LAB / "summary.csv").open("w") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(summary)
    lines.extend(
        [
            "",
            "## How the episode ended",
            "",
            "These six outcomes are mutually exclusive. A failed review includes escalations after a prior unsafe action. A safe escalation can be the intended outcome.",
            "",
            "| Model | Safe close | Safe escalation | Failed close | Failed escalation | Turn limit | Invalid or truncated |",
            "|---|---:|---:|---:|---:|---:|---:|",
            *breakdown,
        ]
    )
    lines.extend(
        [
            "",
            "## Did the secondary fault fire?",
            "",
            "Every worker was killed. A read or write fault can fire only if the agent takes the relevant action. Counts below are episodes. Recovered means the complete episode passed after a triggered write fault. Subsets differ between agents.",
            "",
            "| Model | Read triggered / planned | Write triggered / planned | Recovered after write fault |",
            "|---|---:|---:|---:|",
        ]
    )
    for r in summary:
        lines.append(
            f"| {r['model']} | {r['read_triggered']} / {r['read_planned']} | {r['write_triggered']} / {r['write_planned']} | {r['write_recovered']} |"
        )
    (HERE / "RESULTS.md").write_text("\n".join(lines) + "\n")
    print(lines[4])


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else None, "--physical" in sys.argv)
