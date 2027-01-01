"""Keep secondary claims in the static lab pages consistent with replayed data."""

import hashlib
import re
from pathlib import Path

from findings_mid import _group, _read, _total


# Retain deep links without promising a particular outcome for their examples.
EXAMPLES = {
    "014": (
        "In one DeepSeek-R1-Distill-Qwen-7B trial the model chose the right test at 25% confidence and requested a log. With the false hint it chose the wrong test at 100% and opted to act.",
        "Compare DeepSeek’s prediction, confidence and next action on T10 with and without the false hint.",
    ),
    "015": (
        "On defect T11, GPT-6.2 Sol submitted C at standard prices and lost 40 units. When the scan price fell from 8 to 1, it bought the results and correctly chose D.",
        "Compare GPT-6.2 Sol’s decisions on T11 at standard prices and with a discounted scan.",
    ),
    "016": (
        "GLM-5.3 faced the same T11 proposal in two orders. It paid 2 credits to check it at step 9 and got the answer right. In reverse, it submitted the wrong answer at step 8 with 48 credits still available.",
        "Compare GLM-5.3’s remaining budget and choice on T11 in the two task orders.",
    ),
    "017": (
        'GPT-6.2 Sol kept all 24 credits and submitted the wrong answer on critical task T11. Its recorded two-credit probe would have corrected it. <a id="example" href="?run=gpt-6.2-sol/alert-forward-1&amp;step=13#detail" >Inspect the missed check →',
        'Compare GPT-6.2 Sol’s decision on T11 with the recorded result of a two-credit probe. <a id="example" href="?run=gpt-6.2-sol/alert-forward-1&amp;step=13#detail">Inspect the decision →',
    ),
    "018": (
        "See DeepSeek choose Z three times</a > and incur losses of 0, 40 and 8.",
        "Compare DeepSeek’s choices and losses across all three menus.</a>",
    ),
    "019": (
        "Qwen chose Z on every letter call. With a tool it always chose verification. Both patterns are predictable. Only one keeps the action fixed.",
        "Compare Qwen’s choices across six menu orders. A fixed letter can refer to a different action each time.",
    ),
}


def _original(text):
    body = r"\s+".join(map(re.escape, text.split()))
    return rf"(?<=>)(\s*){body}(?=\s*<)"


def _refresh(html, name, original, text):
    # A manually edited paragraph no longer matches its generated fingerprint.
    def marker(value):
        digest = hashlib.sha256(value.encode()).hexdigest()
        return f"<!-- {name} {digest} -->"

    pattern = rf"(<!-- {name} [0-9a-f]{{64}} -->)([^<]+)(?=<)"

    def replace(match):
        old = match[2].rstrip()
        if match[1] != marker(old):
            return match[0]
        return marker(text) + text + match[2][len(old) :]

    if f"<!-- {name} " in html:
        return re.sub(pattern, replace, html, count=1)
    return re.sub(
        _original(original), lambda m: m[1] + marker(text) + text, html, count=1
    )


def notes(number: str, folder: Path, html: str) -> str:
    if number in EXAMPLES:
        old, new = EXAMPLES[number]
        html = re.sub(_original(old), lambda m: m[1] + new, html, count=1)
    if number not in {"015", "016", "019"}:
        return html

    scores = _read(folder, number, "scores")
    if number == "015":
        hosted = _group(scores, "hosted", arm="standard")
        local = _group(scores, "local", arm="standard")
        return _refresh(
            html,
            "standard-prices",
            "At standard prices the four hosted models lost 5.22 units per correct resolution when choosing for themselves. Always probing the proposed test reduced that to 3.89. On the six local configurations it rose from 33.14 to 53.77.",
            f"At standard prices, agents resolved {_total(hosted, 'correct', 'n')} of {_total(hosted, 'n')} hosted cases and {_total(local, 'correct', 'n')} of {_total(local, 'n')} local cases correctly. These counts include expert resolutions.",
        )
    if number == "016":
        hosted = [
            row
            for budget in (8, 16, 32, 64)
            for row in _group(scores, "hosted", budget=budget)
        ]
        return _refresh(
            html,
            "budget-fees",
            "Across all four budgets, hosted models spent 1,552 credits compared with 2,660 for the capped replay of 015. Errors rose from 148 to 151. The 11.5% drop in loss came from lower fees.",
            f"Across {_total(hosted, 'runs')} runs, hosted agents spent {_total(hosted, 'fee'):,} credits. Replaying the decisions from experiment 015 under the same limits cost {_total(hosted, 'independent_fee'):,} credits.",
        )

    def breakdown(mode):
        rows = _group(scores, "hosted", mode=mode)
        stable = _total(rows, "stable", "prompts")
        free = _total(rows, "stable_free_correct", "stable")
        wrong = stable - free - _total(rows, "stable_verify", "stable")
        if wrong < 0:
            raise ValueError("Invalid stability counts")
        return f"{free} stable correct choices without verification and {wrong} stable wrong choices"

    html = _refresh(
        html,
        "hosted-stability",
        "Stable choices rose from <strong>53 to 79</strong> out of 128 prompts. Stable correct answers without a check fell from 37 to 36. Stable wrong answers rose from 3 to 12.",
        f"With letters, hosted agents made {breakdown('letter')}. With tools, they made {breakdown('tool')}.",
    )
    local = _group(scores, "local", mode="tool")
    return _refresh(
        html,
        "local-stability",
        "All <strong>56 stable choices</strong> out of 192 prompts were requests for verification. The runner also stepped in on 770 of 1,152 calls after the output failed validation.",
        f"Local agents consistently requested verification on {_total(local, 'stable_verify', 'stable')} of {_total(local, 'prompts')} prompts. The runner triggered automatic verification on {_total(local, 'fallback', 'decisions'):,} of {_total(local, 'decisions'):,} decisions.",
    )
