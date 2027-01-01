"""Sync the homepage index, both README archives and their share buttons."""

import argparse
import re
import tempfile
from html import escape, unescape
from pathlib import Path

from build_assets import ROOT, render_index
from lab_pages import END, HOME_URL, NUMBER, START, lab_pages, split_index
from translate_ru import translate, validate

ENTRY = re.compile(
    rf"^\*\*\[([^\]]+)\]\(({re.escape(HOME_URL)}lab/[^?#)]*)(?:[?#][^)]*)?\)\*\*"
)
BUTTON = re.compile(
    r"\[!\[[^\]]+\]\(\.github/share-x(?:\.ru)?\.svg\)\]\(https://x\.com/intent/tweet\?[^)]*\)"
)


def description(page, russian, translator, need_title):
    title = page.title
    keys = ("description", "finding", "intro")
    summary = next(
        (value for value in map(page.field, keys) if value and value != title), ""
    )
    if not summary or (need_title and not title):
        raise ValueError(f"Missing title or description on {page.url}")
    if not russian:
        return title, summary

    ru_title = page.field("h1-ru") or page.ru_label
    ru_summary = next(filter(None, (page.field(k + "-ru") for k in keys)), "")
    parts = [title] if need_title and not ru_title else []
    if not ru_summary:
        parts += re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", summary)
    if parts:
        if not translator:
            raise ValueError(f"Use --translate or supply data-ru on {page.url}")
        result = translator(parts)
        validate(parts, result)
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


def fill_entries(source, pages, russian, translator):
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

    # Collect insertions against the original offsets, never rewrite authored copy.
    additions = {}
    end = next(
        (i + 1 for i, b in enumerate(blocks) if b.startswith("[share-on-x]:")), 1
    )
    for url, start in entries.items():
        if url not in pages:
            raise ValueError(f"No lab page for {url}")
        end = start + 1
        if end < len(blocks) and has_summary(blocks[end]):
            end += 1
        else:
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
        title, summary = description(page, russian, translator, True)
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


def sync_readmes(root, translator=None):
    docs = root / "docs"
    pages = lab_pages(docs)
    links = {url: page.intent for url, page in pages.items()}
    changes = {}
    ru_titles = {}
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
        filled = fill_entries(body, pages, russian, translator)
        result = update(filled, links, label, image)
        if russian:
            for block in result.split("\n\n"):
                entry = ENTRY.match(block)
                if (
                    entry
                    and (title := NUMBER.match(entry[1]))
                    and re.search("[А-Яа-яЁё]", title[2])
                ):
                    ru_titles[entry[2]] = unescape(title[2])
        if marked:
            blocks = result.split("\n\n")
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

    homepage = docs / "index.html"
    if homepage.is_file():
        source = homepage.read_text(encoding="utf-8")
        if START in source or END in source:
            result = render_index(source, pages, ru_titles, translator)
            if source != result:
                changes[homepage] = result

    # Validate all three documents before changing any of them.
    for path, result in changes.items():
        path.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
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
        )
