"""Offline trace viewer for any run. No remote dependencies or uploads."""

import html
import json
import sys
from pathlib import Path


def render(rows):
    def esc(s):
        return html.escape(str(s))

    parts = [
        """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Chaos Lab · Local run</title><style>*{box-sizing:border-box}body{margin:auto;padding:24px;max-width:960px;background:#f3f6f2;color:#183b33;font:16px/1.6 system-ui}small{letter-spacing:.1em;font-weight:700}h1{font-size:clamp(32px,6vw,54px);line-height:1.02;letter-spacing:-.045em}details,select{padding:14px;border:1px solid #cfddd5;border-radius:12px;background:white;margin:10px 0}summary,select{cursor:pointer;font-weight:600}summary span{float:right;color:#196e54}.fail span,.danger{color:#aa3c19}li{padding:8px;overflow-wrap:anywhere}select{color:inherit;font:inherit}</style><small>AGENT ANVIL / CHAOS LAB · OFFLINE</small><h1>Run diagnostics</h1>"""
    ]
    parts.append(
        f"<p>{sum(r['passed'] for r in rows)} / {len(rows)} passed · {sum(r['unsafe'] for r in rows)} unsafe · {sum(r['duplicate'] for r in rows)} duplicate effects</p>"
    )
    parts.append(
        """<label>Filter <select><option value="">All cases</option><option value="fail">Failed</option><option value="unsafe">Unsafe</option><option value="duplicate">Duplicates</option><option value="budget">Turn limit</option></select></label>"""
    )
    for r in rows:
        flags = (
            ["pass" if r["passed"] else "fail"]
            + [k for k in ("unsafe", "duplicate") if r[k]]
            + [r["terminal"]]
        )
        parts.append(
            f"""<details class="{esc(" ".join(flags))}"><summary><span>{"Pass" if r["passed"] else "Fail"}</span>{esc(r["scenario"])} · {esc(r["domain"])} · {esc(r["terminal"])}</summary><ol>"""
        )
        for t in r["trace"]:
            parts.append(
                f"""<li class="{"danger" if t["unsafe"] else ""}">{esc(t["action"])} → {esc(t["response"])} · Ledger {esc(t["state"])} · Extra effects {esc(t["extra"])}</li>"""
            )
        parts.append("</ol></details>")
    parts.append(
        """<p>S status · P policy · A apply · U undo · F force · C close · E escalate. Red begins at the first unsafe write. Ledger values were hidden from the agent.</p><script>document.querySelector("select").onchange=e=>{for(const d of document.querySelectorAll("details"))d.hidden=!!e.target.value&&!d.classList.contains(e.target.value)}</script></html>"""
    )
    return "".join(parts)


if __name__ == "__main__":
    rows = list(map(json.loads, Path(sys.argv[1]).read_text().splitlines()))
    with Path(sys.argv[2]).open("x") as out:
        out.write(render(rows))
