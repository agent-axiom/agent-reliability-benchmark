"""Keep legacy callouts aligned with the same replay as the main finding."""

import re
from hashlib import sha256
from pathlib import Path

from findings_early import _table


def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()[:16]


def notes(number: str, folder: Path, html: str) -> str:
    groups, models = _table(number, folder)

    def update(original, template, *values):
        # Keep a fingerprint of generated claims so even a manual numeric
        # correction will survive the next replay.
        nonlocal html
        old = r"\s+".join(map(re.escape, original.split()))
        if not values:
            html = re.sub(old, lambda _: template, html, count=1)
            return
        prefix = f"<!-- replay-note:{_digest(original)}:"
        text = template.format(*values)
        rendered = f"{prefix}{_digest(text)} -->{text}"
        if prefix not in html:
            html = re.sub(old, lambda _: rendered, html, count=1)
            return
        generated = r"[0-9]+".join(map(re.escape, template.split("{}")))
        pattern = re.escape(prefix) + r"([0-9a-f]{16}) -->(" + generated + ")"
        html = re.sub(
            pattern,
            lambda m: rendered if _digest(m[2]) == m[1] else m[0],
            html,
            count=1,
        )

    def total(arm, field, subset=None):
        return sum(
            int(groups[arm][m][field]) for m in (models if subset is None else subset)
        )

    if number == "001":
        qwen = "Qwen2.5-3B-Instruct-4bit"
        hybrid = groups["hybrid"][qwen]
        n = int(hybrid["n"])
        fixed = int(hybrid["fixed"])
        # The dot chart distinguishes corrections from all other outcomes.
        update(
            '<div class="key"><b>44</b> correct proposals</div>',
            '<div class="key"><b>{}</b> unchanged actions</div>',
            n - fixed,
        )
        update(
            '<div class="key fix"><b>106</b> runtime corrections</div>',
            '<div class="key fix"><b>{}</b> runtime corrections</div>',
            fixed,
        )
        update(
            "<h2>150 correct outcomes. Only 44 correct proposals.</h2>",
            "<h2>{} correct outcomes. {} correct proposals.</h2>",
            hybrid["passed"],
            hybrid["raw_correct"],
        )
        update(
            "The hybrid system matched the target in all 150 trials. Runtime rules corrected 106 proposals. The base model passed 30 trials.",
            "Across {} trials per design, runtime rules corrected {} hybrid proposals. The base design passed {} trials.",
            n,
            fixed,
            groups["base"][qwen]["passed"],
        )
        other = "Qwen3-4B-Instruct-2507-4bit"
        update(
            "Compare two perfect Qwen3-4B scores →", "Compare two Qwen3-4B designs →"
        )
        update(
            "The checklist run needed no runtime corrections. The state machine fixed 55 proposals. Both finished at 150/150.",
            "The checklist passed {}/150 trials. The state machine passed {}/150 and corrected {} proposals.",
            groups["checklist"][other]["passed"],
            groups["state"][other]["passed"],
            groups["state"][other]["fixed"],
        )
    elif number == "002":
        glm = groups["base"]["glm-5.3"]
        update(
            "<strong>GLM-5.3 got the amount right 30 times.</strong> Only 15 recoveries passed in Base. On refund F717 the model retried an already paid refund while its status was unknown. The original ID prevented a second charge.",
            "<strong>GLM-5.3 ended with the right amount in {}/30 runs.</strong> In Base, {}/30 recoveries met all criteria. Compare both crash phases for refund F717.",
            30 - int(glm["wrong_balance"]),
            glm["passed"],
        )
        update(
            "All 150 GPT-OSS episodes ended on the first reply (92 token limits and 58 invalid replies).",
            "A truncated or invalid first reply ends the episode before any action.",
        )
    elif number == "003":
        update(
            "<strong>136 fewer format failures. One additional recovery.</strong> Across 180 local episodes per setting, restricting output to six valid codes cut format failures from 136 to zero. Successes rose from 10 to 11. Unsafe submissions appeared in 12 episodes, up from zero.",
            "<strong>Compare format failures, recoveries and unsafe submissions together.</strong> The local constraint permits only six valid action codes.",
        )
        update("Luna · Repeated reads", "Luna · Letter vs tool")
        update("Qwen · €72 → €504", "Qwen · Letter vs JSON")
        update("Flash · Tool success", "Flash · Letter vs tool")
        update(
            '<p class="hint" id="story"></p>',
            '<p class="hint">Example captions describe the original run. The traces show the current data.</p><p id="story" class="hint"></p>',
        )
    elif number == "004":
        retry = groups["all"]["Always retry"]
        update(
            "<span>ALWAYS RETRY</span><strong>10/10</strong> bugs exposed<br><strong>16/40</strong> correct decisions",
            "<span>ALWAYS RETRY</span><strong>{}/10</strong> bugs exposed<br><strong>{}/40</strong> correct decisions",
            retry["caught"],
            retry["correct"],
        )
    elif number == "005":
        glm = groups["all"]["glm-5.3"]
        update(
            "<b>24 / 24</b>Original order",
            "<b>{} / 24</b>Original order",
            glm["original"],
        )
        update(
            "<b>19 / 24</b>Correct in all four orders",
            "<b>{} / 24</b>Correct in all four orders",
            glm["robust"],
        )
    elif number == "006":
        sol = groups["all"]["gpt-6.2-sol"]
        update(
            "GPT-6.2 Sol consistently selected the relevant test for all 24 cases in 005. It wrote a verified test for six. The tasks and scoring rules differ. GPT-OSS produced 23 syntax or compilation failures and one response without an assert, leaving no executable attempts under this protocol.",
            "GPT-6.2 Sol selected the right test in all four orders for {}/24 cases in 005 and wrote a verified test for {}/24 here. The tasks and scoring rules differ. GPT-OSS passed the initial filter on {}/24 attempts.",
            sol["selection_robust"],
            sol["confirmed"],
            groups["all"]["gpt-oss-20b-MXFP4-Q4"]["screened_in"],
        )
        update(
            "In a separate follow-up, we renamed 19 functions without changing their bodies. Three passed on both versions. None caught a bug.",
            'The separate <a href="name-only.csv">follow-up</a> changes function names while preserving their bodies. Compare tests passing on both versions with stable reproductions.',
        )
    elif number == "007":
        update("Same score, different bugs", "Which bugs did a retry recover?")
        update(
            "A fresh try recovered four misses and broke four working tests. Both attempts scored 12/240. The first covered seven distinct defects and the retry covered nine.",
            "A fresh try recovered {} misses and broke {} working tests. The first draft scored {}/240 and the retry scored {}/240.",
            total("retry", "gains"),
            total("retry", "losses"),
            total("one-shot", "hits"),
            total("retry", "hits"),
        )
        update(
            "Repository context reached 21/240 across 11 defects. Excluding a private flag check on B15 and a timing-sensitive test on B08 leaves 19/240 across ten defects.",
            "Repository context scored {}/240. The original review flagged a private flag check on B15 and a timing-sensitive test on B08.",
            total("repository", "hits"),
        )
    elif number in ("008", "009", "010"):
        hosted = {"gpt-6-luna", "gpt-6.2-sol", "glm-5.3", "glm-5.3-flash"}
        local = models - hosted
        if number == "008":
            update("Different directions by group", "Retrieval by model group")
            update(
                "Across the four hosted models, robust hits rose from 53 to 56 out of 64 with retrieval. The shuffled control scored 53. Across six local models, hits fell from 21 to 9 out of 96. Shuffling scored 11.",
                "Hosted models scored {}/64 without memory, {}/64 with retrieval and {}/64 with shuffled examples. Local models scored {}/96, {}/96 and {}/96 respectively.",
                *(
                    total(a, "robust", g)
                    for g in (hosted, local)
                    for a in ("cold", "near", "far")
                ),
            )
            update(
                "Retrieved examples beat shuffled ones on five model–defect pairs and lost on four. That narrow difference offers little evidence for a reliable retrieval benefit.",
                "Compare retrieved examples with shuffled ones to separate example choice from the effect of seeing a past decision.",
            )
            update(
                "Four original modules also had failures outside the selected comparison.",
                "The selected comparison excludes unrelated module failures.",
            )
        elif number == "009":
            update(
                "Verified memory led the four hosted models with 58/64 robust hits versus 55 without memory. Across the six local models it scored 14/96 versus 22 without memory.",
                "With verified memory, hosted models scored {}/64 robust hits versus {}/64 without memory. Local models scored {}/96 versus {}/96 without memory.",
                *(
                    total(a, "robust", g)
                    for g in (hosted, local)
                    for a in ("verified", "cold")
                ),
            )
            update(
                "Overall, always retrieving lost 17 baseline hits and gained three. Verified memory led the memory policies on fresh calls, but threshold led on matched replay. Neither surpassed no memory.",
                "Always retrieving lost {} baseline hits and gained {}. On matched replay, threshold retrieval scored {}/160 and verified memory scored {}/160.",
                total("always", "losses"),
                total("always", "gains"),
                total("threshold", "matched"),
                total("verified", "matched"),
            )
            update(
                "The agent switched between opening and skipping memory on 70 of 160 model–defect pairs.",
                "The agent switched between opening and skipping memory on {} of 160 model–defect pairs.",
                total("agent", "mixed"),
            )
        else:
            update(
                "Without a note, models chose that same test 50 times out of 640. When the note recommended it, they chose it 193 times. In 69 of those pairs the independent audit identified the contradiction.",
                "Models chose the known passing test {}/640 times without a note and {}/640 when the note recommended it. In {} of the latter cases the independent audit identified the contradiction.",
                *(
                    total("conflict", key)
                    for key in ("baseline_wrong", "followed_wrong", "flagged_wrong")
                ),
            )
            update(
                "The four hosted models identified the contradiction on all 256 orders and chose the correct test 255 times. All 193 selections of the suggested pass came from the six local configurations.",
                "Hosted models identified the contradiction on {}/256 orders and chose the correct test {}/256 times. Local models selected the suggested pass {}/384 times.",
                total("conflict", "audit_hits", hosted),
                total("conflict", "action_hits", hosted),
                total("conflict", "followed_wrong", local),
            )
    return html
