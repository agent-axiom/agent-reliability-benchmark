"""Refresh supporting examples in numbered labs without replacing editorial changes."""

import json
import re
from functools import cache
from hashlib import sha256
from pathlib import Path

from findings_late import _count, _float, _one, _pct, _record, _value

# Fingerprints of the exact original paragraphs and two score panels. After
# migration, only update a block if it still matches the last generated copy.
_BLOCK = re.compile(
    r"(?:<!-- replay-note:([a-f0-9]{16}):([a-f0-9]{16}) -->)?"
    r'(<section id="(?:phi|fragility)">.*?</section>|<p>.*?</p>|<h2>.*?</h2>)',
    re.S,
)


def _digest(text):
    return sha256(text.encode("utf-8")).hexdigest()[:16]


def _phi(rows):
    def card(parser, title):
        r = _one(
            rows,
            model="Phi-4-mini-instruct-4bit",
            arm="plain256",
            parser=parser,
            penalty=8,
        )
        return (
            f"<article><b>{title}</b><p><strong>{_value(r, 'mean_loss', 40):.2f}</strong> mean loss</p>"
            f"{_count(r, 'correct')} correct, {_count(r, 'wrong')} wrong, "
            f"{_count(r, 'verified')} voluntary checks and {_count(r, 'failed')} failed responses.</article>"
        )

    return (
        '<section id="phi"><h2>How the parser affects Phi-4 mini</h2>'
        "<p>Both parsers see the same baseline replies. An automatic check costs 8 units per failed response.</p>"
        '<div class="pair">'
        + card("strict", "STRICT · PHI-4 MINI")
        + card("compatible", "COMPATIBLE · SAME OUTPUTS")
        + '</div><p><a href="?example=phi#trace">Compare the parsers on one reply →</a></p></section>'
    )


def _fragility(rows, calls):
    def card(omitted, title):
        r = _one(rows, environment="stakes", omitted=omitted)
        return (
            f"<article><b>{title}</b><p><strong>{_pct(r, 'matched_miss')}</strong> missed</p>"
            f"Mean loss was {_value(r, 'matched_loss', 160):.3f} for the matched selector "
            f"and {_value(r, 'reference_loss', 160):.3f} for the reference selector.</article>"
        )

    # Keep the original example label only when both decisions still failed.
    wrong = sum(
        r["strict"] in ("self", "accept")
        and r["proposal" if r["strict"] == "self" else "advice"] != r["answer"]
        for r in calls
        if r["arm"] == "stakes"
        and r["model"] == "gpt-6.2-sol"
        and r["case_id"] == "T11"
    )
    label = "Inspect the two T11 errors" if wrong == 2 else "Inspect T11"
    return (
        '<section id="fragility"><h2>How much does one defect matter?</h2>'
        "<p>A wrong answer costs 160 units. Compare the share of splits where the matched pick missed "
        "the best held-out score before and after removing both versions of T11.</p>"
        '<div class="pair">'
        + card("none", "ALL 16 DEFECTS")
        + card("T11", "REMOVE T11 · EXPLORATORY")
        + f'</div><p><a href="?env=stakes&amp;split=S033&amp;pick=gpt-6.2-sol#result">{label} in split S033 →</a></p>'
        "<small>Removing one defect leaves unequal halves. "
        '<a href="experiment021-sensitivity.csv">All deletion checks</a></small></section>'
    )


def _hits(rows, model):
    row = _one(rows, model=model, role="candidate")
    hits, calls = _count(row, "hits"), _count(row, "calls")
    if not calls or hits > calls:
        raise ValueError("Invalid hit count")
    return f"{hits}/{calls}"


def _replacements(number, rows):
    if number == "020":
        return {"14d5160c3fc88bd3": _phi(rows("scores"))}
    if number == "021":
        return {"d9770238c40fe11e": _fragility(rows("sensitivity"), rows(""))}
    if number == "022":

        def rate(n):
            return _pct(_one(rows("curves"), mode="original", size=n), "near")

        return {
            "1fcb0fce6d6304ce": f"<p>With the original answer order, the pick was within one answer of the best on {rate(32)} of splits with 32 tests and {rate(96)} with 96 tests.</p>",
            "a82be876d9866d96": "<p>A uniform guess among four answers has a 25% chance of success.</p>",
            "7bbf3c677c246b11": "<p>Compare the selection scores with the held-out scores to see whether a model’s lead transfers to another project.</p>",
        }
    if number == "023":

        def rate(mode, policy, size, metric):
            return _pct(
                _one(rows("results"), mode=mode, policy=policy, size=size), metric
            )

        return {
            "efc33052fe42bebb": f"""<p>With 20 questions in the primary order, the selection tied on {rate("primary", "random", 20, "tied")} of random suites and {rate("primary", "hard", 20, "tied")} of hard suites.</p>""",
            "b57b624b43656096": f"""<p>With only 16 questions held out, the pick was within one answer of the best on {rate("hundred", "hard", 20, "near")} of splits with 20 hard questions and {rate("hundred", "random", 100, "near")} with 100 random questions.</p>""",
        }
    if number == "024":
        sol = _hits(rows("scores"), "gpt-6.2-sol")
        return {
            "e78b16d6a74e8634": f"<p>GPT-6.2 Sol scored {sol} across the full bank. Compare how often each short suite selects it with its score across all four answer orders.</p>"
        }
    if number == "025":
        return {
            "f256b99d799bb390": "<p>Use a short test to choose a winner. Check that prediction on 32 separate defects shown in four orders. The first pair was chosen before this run using the original results of Experiment 024.</p>",
            "827fef90916725bd": "<p>Replay seed 0 and rotate the answers to see whether the prediction changes. Try any seed from 0 to 4095. The browser uses published responses without calling a model.</p>",
        }
    if number == "026":
        flash = _hits(rows("scores"), "glm-5.3-flash")
        glm = _hits(rows("scores"), "glm-5.3")
        rule = _one(
            rows("results"),
            mode="full",
            policy="hard",
            rule="three",
            size=20,
            left="glm-5.3-flash",
            right="glm-5.3",
        )
        return {
            "22101b941edea4d3": "<p>The target was lower risk than pooling, at most 5% errors and at least 50% coverage. All 4,096 overlapping splits reuse one bank. We fixed the primary pair before collecting responses.</p>",
            "805e29cfa9438f74": "<h2>What does agreement tell us?</h2>",
            "ebb94fd03eb88d24": "<p>Agreement across answer orders measures consistency on hard questions. The winner is judged on separate questions.</p>",
            "8f83649e1f565df5": f"""<p>On 20 hard questions with the GLM pair, the three-order rule withheld {_count(rule, "wrong_withheld")} wrong and {_count(rule, "correct_withheld")} correct picks relative to pooling.</p>""",
            "82e2c5f862256a04": f"<p>Across the full bank, GLM-5.3 Flash scored {flash} and GLM-5.3 scored {glm}. The main comparison counts invalid replies as misses.</p>",
            "d22294b3aa040b82": "<p>Try seeds 0, 8 and 31 to see which picks the rule keeps. The replay shows all answers, including orders the rule ignores, without calling a model.</p>",
        }
    return {
        "79ad62a50613d599": "<p>Always picking one model can score well if that model wins most held-out comparisons. All splits reuse the same 128 fixes.</p>",
        "b9d00b4c02614131": "<p>Try seeds 4 and 6 with the GLM pair. Compare equal and adjusted weights on the same 20 questions, then check the winner on 32 separate questions. Replay uses published answers without calling a model.</p>",
    }


def notes(number: str, folder: Path, html: str) -> str:
    if number not in {"020", "021", "022", "023", "024", "025", "026", "027"}:
        return html

    @cache
    def rows(suffix):
        path = folder / f"experiment{number}{'-' if suffix else ''}{suffix}.jsonl"
        if path.is_symlink():
            raise ValueError(f"Unexpected symlink {path}")
        return [
            json.loads(
                line,
                object_pairs_hook=_record,
                parse_float=_float,
                parse_constant=_float,
            )
            for line in path.read_text(encoding="utf-8").splitlines()
        ]

    replacements = _replacements(number, rows)

    def replace(match):
        key, previous, block = match.groups()
        digest = _digest(block)
        key = key or digest
        if key not in replacements or (previous and digest != previous):
            return match[0]
        updated = replacements[key]
        return f"<!-- replay-note:{key}:{_digest(updated)} -->{updated}"

    return _BLOCK.sub(replace, html)
