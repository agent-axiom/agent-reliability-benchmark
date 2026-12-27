"""Bundle a verified local or full report into a self-contained HTML file."""

import argparse
import base64
import json
from pathlib import Path
from lab import ROOT, LOCAL, MODELS
from replay import OUT, read, score
from menu_check import check, MODEL
from stability import replay_menu


def build(src, target):
    data = read(src / "experiment018.jsonl")
    models = LOCAL if {r["model"] for r in data} == set(LOCAL) else MODELS
    rows, scores, pairs = score(data, models, published=True)
    assert scores == read(src / "experiment018-scores.jsonl")
    assert pairs == read(src / "experiment018-pairs.jsonl")
    assets = {
        "experiment018.jsonl": rows,
        "../transfer/experiment008-cases.jsonl": read(
            OUT / "../transfer/experiment008-cases.jsonl"
        ),
    }
    page = (OUT / "index.html").read_text()
    script = (OUT / "view.js").read_text()
    css = (OUT / "../lab.css").read_text()
    icon = (
        "data:image/svg+xml;base64,"
        + base64.b64encode((ROOT / "docs/mark.svg").read_bytes()).decode()
    )
    page = page.replace("../../mark.svg", icon)
    page = page.replace(
        '<link rel="stylesheet" href="../lab.css" />',
        "<style>" + css + "\n[hidden]{display:none!important}</style>",
    )
    page = page.replace('<script defer src="view.js"></script>', "")
    if (src / "experiment018-menu.jsonl").exists():
        menu, stability = replay_menu(
            rows, read(src / "experiment018-menu.jsonl"), models, published=True
        )
        assert stability == read(src / "experiment018-stability.jsonl")
        assets["experiment018-menu.jsonl"] = menu
    elif (src / "menu-check.jsonl").exists():
        m = check(src / "menu-check.jsonl", src / "experiment018.jsonl")
        primary = [r for r in rows if r["model"] == MODEL]
        count = sum(r["code"] == "Z" for r in primary)
        diagnostic = f"""
        <section id="menu-check">
          <div class="tag">FOLLOW-UP · ONE MODEL · SEPARATE FROM MAIN SCORES</div>
          <h2>Same answer or same letter?</h2>
          <p>DeepSeek-R1-Distill-Qwen-7B chose Z on {count} of {len(primary)} decisions.
          That pattern prompted a follow-up on this checkpoint alone.
          We took its 96 disagreements at 40% and 95% and ran each prompt with all three
          cyclic assignments of the actions to X, Y and Z. Test order, advice and accuracy stayed fixed.</p>
          <p><b>{m["letter"]} / {m["total"]}</b> prompts produced the same letter under every assignment.
          <b>{m["action"]} / {m["total"]}</b> produced the same action under every assignment.
          Repeating the original assignment reproduced {m["rerun"]} of {m["total"]} actions.</p>
          <p>When an agent always picks Z, it will use its proposal once, take the advice once and verify once.
          In this interface letter and menu position move together. This check cannot distinguish a position preference from a token preference.</p>
        </section>
        """
        page = page.replace(
            "<section>\n        <h2>How to read the experiment",
            diagnostic + "<section>\n        <h2>How to read the experiment",
        )
        assert 'id="menu-check"' in page
        page = page.replace(
            "Inspect a disagreement ↓</a>",
            'Inspect a disagreement ↓</a> · <a href="#menu-check">Menu check ↓</a>',
        )
    payload = json.dumps(assets, separators=(",", ":")).replace("<", "\\u003c")
    assert "</script" not in script.lower()
    page = page.replace(
        "</body>",
        "<script>window.previewData=" + payload + ";\n" + script + "\n</script></body>",
    )
    assert (
        'src="view.js"' not in page
        and "../lab.css" not in page
        and "<script>window.previewData=" in page
    )
    target.write_text(page)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    parser = argparse.ArgumentParser()
    parser.add_argument("src", type=Path)
    parser.add_argument("target", type=Path)
    args = parser.parse_args()
    build(args.src, args.target)
