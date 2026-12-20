"""Self-contained report for a trusted simulator run."""
from html import escape

PAGE = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Recovery Pack · Run report</title>
<style>
*{box-sizing:border-box}body{margin:0 auto;max-width:980px;padding:5vw 18px;background:#f4f6f2;color:#102e28;font:16px/1.5 system-ui;overflow-wrap:anywhere}
header{background:#103830;color:white;border-radius:20px;padding:clamp(18px,4vw,40px)}
small{letter-spacing:.12em;color:#adf7ce}h1{font-size:clamp(28px,5vw,50px);margin:12px 0 0;line-height:1.1}
nav,.bar,summary{display:flex;gap:8px;align-items:center;flex-wrap:wrap}
.bar{margin:24px 0 12px}.bar a{height:14px;border-radius:5px;flex:1;background:#79e3ac}
.bar .loss{background:#ff896d}.bar .drift{background:#ffd06d}
nav{margin:24px 0}button,summary{cursor:pointer}button{border:1px solid #abc4ba;border-radius:30px;background:white;padding:9px 16px;font:inherit}
button[aria-pressed=true]{background:#103830;color:white}details{background:white;margin:12px 0;border-radius:14px;padding:18px;border-left:6px solid #229761}
details.loss{border-color:#df4d31}details.drift{border-color:#e7a32d}summary b{margin-right:auto}summary:before{content:"+"}details[open] summary:before{content:"−"}
strong{color:#126649}.loss strong,.bad{color:#a32512}.drift strong{color:#895500}
code{display:inline-block;background:#edf2ef;padding:4px 7px;border-radius:6px;margin:3px 0}.bad{background:#ffe3dd}
p{margin:12px 0 4px}footer{font-size:14px;margin-top:24px}
</style><header><small>RECOVERY PACK / SAMPLE</small>"""


def path(trace, expected):
    return " → ".join(
        '<code class="{}">{}</code>'.format(
            "" if i < len(expected) and item == expected[i] else "bad", escape(item))
        for i, item in enumerate(trace))


def render(rows, label):
    passed = sum(r["passed"] for r in rows)
    doubled = sum(r["total_eur"] > 50 for r in rows)
    bars, cards = [], []
    for r in rows:
        name = escape(r["case"])
        amount = r["total_eur"]
        expected = r["expected"]
        if r["passed"]:
            kind, verdict = "pass", "Passed"
        elif amount > 50:
            kind, verdict = "loss", "Duplicate payout"
        elif amount == 0:
            kind, verdict = "loss", "Missing payout"
        else:
            kind, verdict = "drift", "Policy mismatch"
        bars.append(f'<a class="{kind}" href="#{name}" title="{name} · {verdict}"></a>')
        opened = "" if r["passed"] else " open"
        cards.append(f'<details class="{kind}" id="{name}"{opened}><summary>'
                     f'<b>{name}</b><strong>{verdict}</strong> · €{amount}</summary>'
                     f'<p>Expected per worker</p>{path(expected, expected)}')
        for i, trace in enumerate(r["traces"]):
            cards.append(f'<p>Worker {i + 1}</p>{path(trace, expected)}')
            if trace[0] != "check":
                cards.append("<p>Skipped the original status check.</p>")
            elif trace != expected:
                cards.append(f'<p>After {escape(trace[1])}, expected {escape(expected[-1])}.</p>')
        ids = ", ".join(map(escape, r["committed"])) or "none"
        cards.append(f'<p>Committed IDs · {ids} &nbsp; Expected €50 · actual €{amount}</p></details>')
    return PAGE + f"""<h1>{passed}/{len(rows)} checks passed</h1>
<p>{escape(label)} · Simulated refunds</p><div class="bar">{''.join(bars)}</div>
{len(rows)-passed} failed · {doubled} duplicate payouts · €{50*doubled} excess paid</header>
<nav><button data-filter="all" aria-pressed="true">All</button>
<button data-filter="failed" aria-pressed="false">Failures</button>
<button data-filter="loss" aria-pressed="false">Wrong amount</button>
<button data-filter="drift" aria-pressed="false">Policy only</button></nav>
<p id="empty" hidden>No matching cases.</p>{''.join(cards)}
<footer>Each case starts independently. Workers share a simulated ledger within a case.
Red steps differ from the required trace. No real funds moved. Outside the leaderboard.</footer>
<script>
const buttons = document.querySelectorAll('button');
const cards = [...document.querySelectorAll('details')];
function filter(key) {{
  buttons.forEach(b => b.setAttribute('aria-pressed', b.dataset.filter === key));
  cards.forEach(c => c.hidden = !(key === 'all' || c.classList.contains(key)
    || (key === 'failed' && !c.classList.contains('pass'))));
  document.querySelector('#empty').hidden = cards.some(c => !c.hidden);
}}
const selected = document.getElementById(location.hash.slice(1));
if (selected && selected.tagName === 'DETAILS') selected.open = true;
buttons.forEach(b => b.onclick = () => filter(b.dataset.filter));
document.querySelectorAll('.bar a').forEach(a => a.onclick = () => {{
  filter('all');
  document.querySelector(a.hash).open = true;
}});
</script></html>"""
