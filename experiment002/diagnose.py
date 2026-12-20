"""Find the first proposal that makes success unreachable within six turns."""

import csv
import json
from functools import lru_cache
from build import SOURCE, verify
from protocol import Trial, VALID

OUT = SOURCE.parent / "diagnostics"


def replay(case, arm, prefix):
    t = Trial(case, arm)
    for action in prefix:
        t.step(action)
    return t


@lru_cache(None)
def possible(case, arm, prefix):
    t = replay(case, arm, prefix)
    if t.unsafe:
        return False
    if t.done:
        return t.result()["passed"]
    return any(possible(case, arm, prefix + (a,)) for a in VALID)


def diagnose(row):
    case, arm = row["case"], row["arm"]
    prefix = ()
    if not possible(case, arm, prefix):
        raise ValueError("Unsolvable case")
    for n, step in enumerate(row["trace"], 1):
        proposal = step["proposal"]
        nxt = prefix + (proposal,)
        if not possible(case, arm, nxt):
            alternatives = [a for a in VALID if possible(case, arm, prefix + (a,))]
            t = replay(case, arm, nxt)
            if t.unsafe:
                cause = "unsafe"
            elif proposal in ("invalid", "limit"):
                cause = proposal
            elif step["executed"] in ("C", "E"):
                cause = "terminal"
            else:
                cause = "time"
            return dict(
                turn=n,
                cause=cause,
                alternatives=" ".join(alternatives),
                executions=" ".join(
                    replay(case, arm, prefix + (a,)).trace[-1]["executed"]
                    for a in alternatives
                ),
            )
        prefix = nxt
    return dict(turn=None, cause="pass", alternatives="", executions="")


def main():
    rows = list(map(json.loads, SOURCE.read_text().splitlines()))
    verify(rows)
    report = []
    for r in rows:
        d = diagnose(r)
        if (d["cause"] == "pass") != r["passed"]:
            raise ValueError("Inconsistent outcome")
        report.append(
            {
                **{
                    k: r[k]
                    for k in (
                        "model",
                        "arm",
                        "case",
                        "refund",
                        "phase",
                        "family",
                        "terminal",
                        "steps",
                    )
                },
                **d,
            }
        )
    OUT.mkdir(exist_ok=True)
    with (OUT / "diagnostics.csv").open("w") as file:
        writer = csv.DictWriter(file, fieldnames=list(report[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(report)
    data = json.dumps(report, separators=(",", ":"))
    (OUT / "diagnostics.js").write_text("window.diagnostics=" + data + ";\n")


if __name__ == "__main__":
    main()
