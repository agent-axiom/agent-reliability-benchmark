"""Refresh experiment buttons in both root READMEs using the site's post generator."""

import re

from build_assets import HOME_URL, ROOT, LabPage, share_intent

ENTRY = re.compile(
    rf"^\*\*\[([^\]]+)\]\(({re.escape(HOME_URL)}lab/[^?#)]*)(?:[?#][^)]*)?\)\*\*"
)
BUTTON = re.compile(
    r"\[!\[[^\]]+\]\(\.github/share-x(?:\.ru)?\.svg\)\]\(https://x\.com/intent/tweet\?[^)]*\)"
)


def lab_intents(docs):
    links = {}
    for path in (docs / "lab").rglob("index.html"):
        page = LabPage(path.read_text(encoding="utf-8"))
        text, url = page.share_post(path.relative_to(docs))
        links[url] = share_intent(text, url)
    return links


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


def sync_readmes(root):
    links = lab_intents(root / "docs")
    changes = {}
    for name, label, image in (
        ("README.md", "Share on X", ".github/share-x.svg"),
        ("README.ru.md", "Поделиться в X", ".github/share-x.ru.svg"),
    ):
        path = root / name
        source = path.read_text(encoding="utf-8")
        result = update(source, links, label, image)
        if result != source:
            changes[path] = result

    # Parse both languages before changing either file.
    for path, result in changes.items():
        path.write_text(result, encoding="utf-8")


if __name__ == "__main__":
    sync_readmes(ROOT)
