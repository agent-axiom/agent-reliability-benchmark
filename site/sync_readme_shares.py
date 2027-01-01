"""Fill missing lab entries and refresh their X buttons in both root READMEs."""

import argparse
import re
import tempfile
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from build_assets import HOME_URL, ROOT, LabPage, share_intent
from translate_ru import translate, validate

ENTRY = re.compile(
    rf"^\*\*\[([^\]]+)\]\(({re.escape(HOME_URL)}lab/[^?#)]*)(?:[?#][^)]*)?\)\*\*"
)
BUTTON = re.compile(
    r"\[!\[[^\]]+\]\(\.github/share-x(?:\.ru)?\.svg\)\]\(https://x\.com/intent/tweet\?[^)]*\)"
)


NUMBER = re.compile(r"^(?:(?:Experiment|Эксперимент)\s+)?(\d{3,})\s*·\s*(.+)$", re.I)
TITLE_ID = re.compile(r"\s*[·|—-]\s*(?:Agent Anvil|Experiment)\s+(\d{3,})$", re.I)


class HomeLabels(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.labels = {}
        if path.is_file():
            self.feed(path.read_text(encoding="utf-8"))
            self.close()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "a" and attrs.get("href") and attrs.get("data-ru"):
            url = urlsplit(urljoin(HOME_URL, attrs["href"]))
            label = attrs["data-ru"].rstrip(" →↗")
            if (
                url.netloc == urlsplit(HOME_URL).netloc
                and url.path.startswith("/lab/")
                and re.search("[А-Яа-яЁё]", label)
                and not re.search(r"@|://|www\.", label, re.I)
            ):
                self.labels[HOME_URL + url.path.lstrip("/")] = label


class Experiment(LabPage):
    """Only use identifiers from the experiment header, title or home navigation."""

    def __init__(self, path, docs, labels):
        self.ids = set()
        super().__init__(path.read_text(encoding="utf-8"))
        self.folder = path.parent
        text, self.url = self.share_post(path.relative_to(docs))
        self.intent = share_intent(text, self.url)
        self.ru_label = labels.get(self.url, "")
        title = TITLE_ID.search(self.field("title"))
        if title:
            self.ids.add(title[1])
        label = NUMBER.match(self.ru_label)
        if label:
            self.ids.add(label[1])
            self.ru_label = label[2]
        if len(self.ids) > 1:
            raise ValueError(
                f"Conflicting experiment numbers in {path}: {sorted(self.ids)}"
            )
        self.number = next(iter(self.ids), None)

    def handle_data(self, data):
        super().handle_data(data)
        if not self.inert_depth:
            badge = re.fullmatch(
                r"\s*Agent Anvil(?:\s+Lab)?\s*/\s*Experiment\s+(\d{3,})\s*", data, re.I
            )
            if badge:
                self.ids.add(badge[1])

    def handle_starttag(self, tag, attrs):
        super().handle_starttag(tag, attrs)
        attrs = dict(attrs)
        if self.inert_depth or not re.search("[А-Яа-яЁё]", attrs.get("data-ru") or ""):
            return
        if tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.copy["description-ru"] = [attrs["data-ru"]]
        elif tag in ("h1", "p") and self.capture:
            self.copy[self.capture + "-ru"] = [attrs["data-ru"]]

    def description(self, russian, translator, need_title):
        title = self.field("h1") or TITLE_ID.sub("", self.field("title"))
        keys = ("description", "finding", "intro")
        summary = next(
            (value for value in map(self.field, keys) if value and value != title), ""
        )
        if not summary or (need_title and not title):
            raise ValueError(f"Missing title or description on {self.url}")
        if not russian:
            return title, summary

        ru_title = self.field("h1-ru") or self.ru_label
        ru_summary = next(filter(None, (self.field(k + "-ru") for k in keys)), "")
        parts = [title] if need_title and not ru_title else []
        if not ru_summary:
            parts += re.split(r"(?<=[.!?])\s+(?=[A-Z0-9])", summary)
        if parts:
            if not translator:
                raise ValueError(f"Use --translate or supply data-ru on {self.url}")
            result = translator(parts)
            validate(parts, result)
            if need_title and not ru_title:
                ru_title, *result = result
            ru_summary = ru_summary or " ".join(result)
        return ru_title, ru_summary

    def heading(self, title, russian):
        heading = f"**[{self.number} · {markdown(title)}]({self.url})**"
        for suffix, en, ru in (
            ("-cases.jsonl", "Cases", "Задачи"),
            (".jsonl", "Responses", "Ответы"),
            ("-results.jsonl", "Results", "Результаты"),
        ):
            filename = f"experiment{self.number}{suffix}"
            if (self.folder / filename).is_file():
                heading += f" · [{ru if russian else en}]({self.url}{filename})"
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
    blocks = body.split("\n\n")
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
            _, summary = pages[url].description(russian, translator, False)
            additions.setdefault(end, []).append(markdown(summary))
        if end < len(blocks) and BUTTON.fullmatch(blocks[end]):
            end += 1

    missing = (page for url, page in pages.items() if url not in entries)
    for page in sorted(missing, key=lambda p: int(p.number or 0), reverse=True):
        if not page.number:
            raise ValueError(f"Missing experiment number for {page.url}")
        if page.number in numbered:
            raise ValueError(f"Duplicate experiment {page.number}")
        title, summary = page.description(russian, translator, True)
        slot = next(
            (n for num, n in numbered.items() if int(num) < int(page.number)), end
        )
        additions.setdefault(slot, []).extend(
            [page.heading(title, russian), markdown(summary)]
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
    labels = HomeLabels(docs / "index.html").labels
    pages = {}
    numbers = set()
    for path in sorted((docs / "lab").rglob("index.html")):
        if path.is_symlink() or not path.resolve().is_relative_to(docs.resolve()):
            raise ValueError(f"Unsafe lab path: {path}")
        page = Experiment(path, docs, labels)
        if page.number in numbers:
            raise ValueError(f"Duplicate experiment {page.number}")
        if page.number:
            numbers.add(page.number)
        pages[page.url] = page
    links = {url: page.intent for url, page in pages.items()}
    changes = {}
    for name, label, image in (
        ("README.md", "Share on X", ".github/share-x.svg"),
        ("README.ru.md", "Поделиться в X", ".github/share-x.ru.svg"),
    ):
        path = root / name
        if path.is_symlink():
            raise ValueError(f"Unsafe README path: {path}")
        source = path.read_text(encoding="utf-8")
        filled = fill_entries(source, pages, name == "README.ru.md", translator)
        result = update(filled, links, label, image)
        if result != source:
            changes[path] = result

    # Parse both languages before changing either file.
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
