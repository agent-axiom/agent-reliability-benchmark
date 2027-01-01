"""Sync the homepage index, both README archives and their share buttons."""

import argparse
import json
import re
import tempfile
from html import escape, unescape
from pathlib import Path

from experiment_data import DATA, sync_data
from experiment_index import index_summaries, render_index
from lab_pages import END, HOME_URL, NUMBER, START, lab_pages, split_index
from replay_inference import local_proposal
from translate_ru import translate, validate

ROOT = Path(__file__).resolve().parents[1]
SOURCES = Path("site/experiment_sources.json")
SUMMARY_KEYS = ("description", "finding", "intro")
INLINE_LINK = re.compile(r"\[([^\]\n]+)\]\([^)]+\)")
ENTRY = re.compile(
    rf"^\*\*\[([^\]]+)\]\(({re.escape(HOME_URL)}lab/[^?#)]*)(?:[?#][^)]*)?\)\*\*"
)
BUTTON = re.compile(
    r"\[!\[[^\]]+\]\(\.github/share-x(?:\.ru)?\.svg\)\]\(https://x\.com/intent/tweet\?[^)]*\)"
)


def source_copy(page):
    """Only track public copy. Layout, data and scripts have their own deploy trigger."""
    fields = {"title": page.title, "title-ru": page.field("h1-ru")}
    for key in SUMMARY_KEYS:
        # After an explicit finding, the next paragraph can be a loading status
        # or a row of counters rather than an introduction.
        if (
            key == "intro"
            and "finding" in fields
            and (
                key not in page.copy
                or list(page.copy).index(key) > list(page.copy).index("finding")
            )
        ):
            continue
        value = page.field(key)
        if value and value != page.title:
            fields[key] = value
            fields[key + "-ru"] = page.field(key + "-ru")
    return {k: v for k, v in fields.items() if v}


def translated(parts, translator, url):
    if not translator:
        raise ValueError(f"Use --translate or supply data-ru on {url}")
    result = translator(parts)
    validate(parts, result)
    return result


def refresh(page, previous, current, translator, result=None):
    """Refresh each changed field, keeping independent editorial copy elsewhere."""
    changes = {}
    missing = {}
    russian = {}
    selections = {}
    for field, keys in (("title", ("title",)), ("summary", SUMMARY_KEYS)):
        if field == "summary" and result:
            changes["summary"], changes["summary-ru"] = result
            continue
        changed = [k for k in keys if previous.get(k) != current.get(k)]
        localized = [
            k for k in keys if previous.get(k + "-ru") != current.get(k + "-ru")
        ]
        if not changed and not localized:
            continue
        # Prefer changed English fields over unrelated translation edits.
        # When both the description and finding change, retain the result too.
        selected = [k for k in (changed or localized) if k in current]
        if not selected:
            selected = [k for k in keys if k in current][:1]
        if not selected:
            raise ValueError(f"Missing {field} on {page.url}")
        if len(selected) > 1 and (
            "intro" in selected or current[selected[0]] == current[selected[1]]
        ):
            selected = selected[:1]
        if changed:
            changes[field] = " ".join(current[key] for key in selected)
        selections[field + "-ru"] = selected
        for key in selected:
            ru = current.get(key + "-ru")
            if ru and (key not in changed or key in localized):
                russian[key] = ru
            else:
                # Never reuse an earlier translation after its source changed.
                english = current[key]
                missing[key] = [english] if field == "title" else sentences(english)
    if missing:
        result = translated(
            [s for group in missing.values() for s in group], translator, page.url
        )
        for key, group in missing.items():
            russian[key] = " ".join(result[: len(group)])
            result = result[len(group) :]
    for field, selected in selections.items():
        changes[field] = " ".join(russian[key] for key in selected)
    return changes


def sentences(text):
    return re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", text)


def description(page, russian, translator, need_title, result=None):
    title = page.title
    fields = source_copy(page)
    key = next((k for k in SUMMARY_KEYS if k in fields), None)
    if not key or (need_title and not title):
        raise ValueError(f"Missing title or description on {page.url}")
    summary = result[0] if result else fields[key]
    if not russian:
        return title, summary

    ru_title = page.field("h1-ru") or page.ru_label
    ru_summary = result[1] if result else fields.get(key + "-ru")
    parts = [title] if need_title and not ru_title else []
    if not ru_summary:
        parts += sentences(summary)
    if parts:
        result = translated(parts, translator, page.url)
        if need_title and not ru_title:
            ru_title, *result = result
        ru_summary = ru_summary or " ".join(result)
    return ru_title, ru_summary


def heading(page, title, russian):
    heading = f"**[{page.number} · {markdown(title)}]({page.url})**"
    for suffix, en, ru in (
        ("-cases.jsonl", "Cases", "Задачи"),
        (".jsonl", "Responses", "Ответы"),
        ("-results.jsonl", "Results", "Результаты"),
    ):
        filename = f"experiment{page.number}{suffix}"
        if (page.folder / filename).is_file():
            heading += f" · [{ru if russian else en}]({page.url}{filename})"
    return heading


def markdown(text):
    """Keep page copy in one paragraph without interpreting Markdown or HTML."""
    text = escape(" ".join(text.split()), quote=False)
    return re.sub(r"[\[\]~*_#|\\\x60]", lambda m: f"&#{ord(m[0])};", text)


def has_summary(block):
    if not block or block.startswith(("#", "**[", "[![")):
        return False
    # A row of links to the leaderboard and data can follow the last experiment.
    return not re.fullmatch(r"\[[^]]+\]\([^)]+\)(?:\s*·\s*\[[^]]+\]\([^)]+\))*", block)


def fill_entries(source, pages, russian, translator, edits, results):
    body = source.rstrip("\n")
    blocks = body.split("\n\n") if body else []
    entries = {}
    numbered = {}
    for i, block in enumerate(blocks):
        match = ENTRY.match(block)
        if not match:
            continue
        title, url = match.groups()
        if url in entries:
            raise ValueError(f"Duplicate README entry for {url}")
        entries[url] = i
        number = NUMBER.match(title)
        if number:
            if number[1] in numbered or (
                url in pages and pages[url].number not in (None, number[1])
            ):
                raise ValueError(f"Conflicting README experiment {number[1]}")
            numbered[number[1]] = i

    # Replace changed fields in place and collect insertions at the original offsets.
    additions = {}
    suffix = "-ru" if russian else ""
    end = next(
        (i + 1 for i, b in enumerate(blocks) if b.startswith("[share-on-x]:")), 1
    )
    for url, start in entries.items():
        if url not in pages:
            raise ValueError(f"No lab page for {url}")
        edit = edits.get(url, {})
        if title := edit.get("title" + suffix):
            entry = ENTRY.match(blocks[start])
            number = NUMBER.match(entry[1])
            if not number:
                raise ValueError(f"Missing experiment number in README for {url}")
            # Keep the existing prefix, campaign URL, data links and their labels.
            offset = entry.start(1) + number.start(2)
            blocks[start] = (
                blocks[start][:offset] + markdown(title) + blocks[start][entry.end(1) :]
            )
        end = start + 1
        summary = edit.get("summary" + suffix)
        if end < len(blocks) and has_summary(blocks[end]):
            if summary:
                links = [m[0] for m in INLINE_LINK.finditer(blocks[end])]
                blocks[end] = " · ".join([markdown(summary), *links])
            end += 1
        else:
            if not summary:
                _, summary = description(pages[url], russian, translator, False)
            additions.setdefault(end, []).append(markdown(summary))
        if end < len(blocks) and BUTTON.fullmatch(blocks[end]):
            end += 1

    missing = (page for url, page in pages.items() if url not in entries)
    for page in sorted(missing, key=lambda p: int(p.number or 0), reverse=True):
        if not page.number:
            raise ValueError(f"Missing experiment number for {page.url}")
        if page.number in numbered:
            raise ValueError(f"Duplicate experiment {page.number}")
        title, summary = description(
            page, russian, translator, True, results.get(page.number)
        )
        slot = next(
            (n for num, n in numbered.items() if int(num) < int(page.number)), end
        )
        additions.setdefault(slot, []).extend(
            [heading(page, title, russian), markdown(summary)]
        )
    for i in sorted(additions, reverse=True):
        blocks[i:i] = additions[i]
    return "\n\n".join(blocks) + source[len(body) :]


def update(source, links, label, image):
    """Each lab entry is a bold link paragraph followed by its summary."""
    body = source.rstrip("\n")
    blocks = body.split("\n\n")
    for i, block in enumerate(blocks):
        match = ENTRY.match(block)
        if not match:
            continue
        title, url = match.groups()
        if url not in links:
            raise ValueError(f"No lab page for {url}")
        if (
            i + 1 == len(blocks)
            or not blocks[i + 1].strip()
            or ENTRY.match(blocks[i + 1])
            or BUTTON.fullmatch(blocks[i + 1])
        ):
            raise ValueError(f"Missing summary for {title}")
        name = title.split(" · ", 1)[0]
        button = f"[![{label} · {name}]({image})]({links[url]})"
        if i + 2 < len(blocks) and BUTTON.fullmatch(blocks[i + 2]):
            blocks[i + 2] = button
        else:
            blocks[i + 1] += "\n\n" + button
    return "\n\n".join(blocks) + source[len(body) :]


def plain_summary(block):
    # Reuse reviewed README copy when first adding summaries to the homepage.
    text = INLINE_LINK.sub(r"\1", block).replace("**", "").replace(chr(96), "")
    return " ".join(unescape(text).split())


def plan_changes(root, pages, translator, results=None):
    results = results or {}
    snapshot = root / SOURCES
    if snapshot.is_symlink() or snapshot.parent.is_symlink():
        raise ValueError(f"Unsafe experiment snapshot: {snapshot}")
    original = snapshot.read_text(encoding="utf-8") if snapshot.exists() else "{}"
    previous = json.loads(original)
    current = {}
    edits = {}
    for url, page in pages.items():
        if not page.number:
            continue
        fields = current[page.number] = source_copy(page)
        result = results.get(page.number)
        if result and (fields.get("finding"), fields.get("finding-ru")) != result:
            raise ValueError(f"Finding was not preserved for {page.number}")
        old = previous.get(page.number, fields)
        if result or old != fields:
            edit = refresh(page, old, fields, translator, result)
            edits[url] = edit
            page.en_label = edit.get("title", page.en_label)
            page.ru_label = edit.get("title-ru", page.ru_label)

    links = {url: page.intent for url, page in pages.items()}
    changes = {}
    encoded = json.dumps(current, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ru_titles = {}
    summaries = {}
    for name, label, image in (
        ("README.md", "Share on X", ".github/share-x.svg"),
        ("README.ru.md", "Поделиться в X", ".github/share-x.ru.svg"),
    ):
        path = root / name
        if path.is_symlink():
            raise ValueError(f"Unsafe README path: {path}")
        source = path.read_text(encoding="utf-8")
        russian = name == "README.ru.md"
        marked = START in source or END in source
        body = source
        if marked:
            before, body, after = split_index(source)
            # Reposition the archive boundary each time a newer page is published.
            body = re.sub(r"(?m)^<details>\n<summary>[^<]+</summary>\n\n", "", body)
            body = body.strip().removesuffix("</details>").strip()
            if "<details" in body or "</details>" in body:
                raise ValueError(f"Unexpected archive structure in {path}")
        filled = fill_entries(body, pages, russian, translator, edits, results)
        result = update(filled, links, label, image)
        blocks = result.split("\n\n")
        for i, block in enumerate(blocks):
            entry = ENTRY.match(block)
            if not entry or not (number := pages[entry[2]].number):
                continue
            summaries.setdefault(number, []).append(plain_summary(blocks[i + 1]))
            if (
                russian
                and (title := NUMBER.match(entry[1]))
                and re.search("[А-Яа-яЁё]", title[2])
            ):
                ru_titles[entry[2]] = unescape(title[2])
        if marked:
            starts = [i for i, block in enumerate(blocks) if ENTRY.match(block)]
            if len(starts) > 1:
                summary = (
                    "Предыдущие эксперименты и инструменты"
                    if russian
                    else "Previous experiments and tools"
                )
                blocks.insert(starts[1], f"<details>\n<summary>{summary}</summary>")
                blocks.append("</details>")
            result = "\n\n".join([before, *blocks, after])
        if result != source:
            changes[path] = result

    homepage = root / "docs/index.html"
    if homepage.is_file():
        source = homepage.read_text(encoding="utf-8")
        if START in source or END in source:
            published = index_summaries(source)
            for url, page in pages.items():
                if not page.number:
                    continue
                edit = edits.get(url, {})
                en, ru = published.get(page.number, summaries[page.number])
                summaries[page.number] = (
                    edit.get("summary", en),
                    edit.get("summary-ru", ru),
                )
            result = render_index(source, pages, ru_titles, translator, summaries)
            if source != result:
                changes[homepage] = result
    if original != encoded:
        changes[snapshot] = encoded
    return changes


def sync_readmes(root, translator=None, *, proposer=None):
    # Validate all documents and translations before advancing the snapshot.
    if (root / DATA).exists() and sync_data(
        root.resolve(), translator, plan_changes, proposer
    ):
        return
    changes = plan_changes(root, lab_pages(root / "docs"), translator)
    for path, result in changes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--infer-metrics",
        action="store_true",
        help="Use the local model only for otherwise unresolved replay methods",
    )
    parser.add_argument(
        "--translate",
        action="store_true",
        help="Download the local translator only if Russian copy is missing",
    )
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as temp:
        sync_readmes(
            ROOT,
            (lambda parts: translate(parts, Path(temp))) if args.translate else None,
            proposer=(lambda passages, rows: local_proposal(Path(temp), passages, rows))
            if args.infer_metrics
            else None,
        )
