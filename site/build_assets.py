"""Prepare the static Worker assets without changing the experiment sources."""

import hashlib
import shutil
import tempfile
from html import escape
from pathlib import Path

from lab_pages import (
    END,
    HOME_URL,
    LINK,
    START,
    LabPage,
    lab_pages,
    share_intent,
    split_index,
)
from translate_ru import translate, validate

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
ASSET_MARKER = "<!-- benchmark-assets -->"
SHARE = (SITE / "share_x.html").read_text(encoding="utf-8").strip()
LAB_LOCALE = (SITE / "lab_share_locale.html").read_text(encoding="utf-8").strip()
HOME_POST = (
    "A refund goes through, but the confirmation never arrives. "
    "Does the AI agent check the status or pay twice?\n\n"
    "Explore tool calls and decisions across 150 simulated store scenarios "
    "in the Agent Reliability Benchmark.\n\nvia @abenchmar"
)


def render_share(text, url):
    intent = escape(share_intent(text, url))
    if url == HOME_URL:
        # The homepage language switcher translates data-ru elements in place.
        return SHARE.format(
            page="home",
            intent=intent,
            lang="",
            label='<span data-ru="Поделиться в X">Share on X</span>',
        )
    button = SHARE.format(
        page="lab",
        intent=intent,
        lang=' lang="ru"',
        label="<span>Поделиться в X</span>",
    )
    return button + "\n" + LAB_LOCALE


def with_profile(source, path=None):
    page = LabPage(source)
    button = render_share(*page.share_post(path)) if path and not page.has_share else ""
    if page.profile_end is not None:
        pos = page.profile_end
        return source[:pos] + button + source[pos:]
    pos, link = page.position, LINK + button
    if pos is None:
        pos, link = page.fallback, f"<header>{link}</header>"
    if pos is None:
        raise ValueError("Lab page needs a header, body, main or h1")
    return source[:pos] + link + source[pos:]


def render_index(source, pages, ru_titles, translator=None):
    """Render the same bilingual links in the checked-in page and in Wrangler."""
    before, _, after = split_index(source)
    ordered = sorted(
        (p for p in pages.values() if p.number),
        key=lambda p: int(p.number),
        reverse=True,
    )
    if not ordered:
        return before + "\n" + after

    def link(page):
        en = page.en_label or page.title
        ru = page.ru_label or page.field("h1-ru") or ru_titles.get(page.url)
        if not en:
            raise ValueError(f"Missing title for {page.url}")
        if not ru:
            if not translator:
                raise ValueError(f"Missing Russian title for {page.url}")
            result = translator([en])
            validate([en], result)
            ru = result[0]
        href = escape(page.url.removeprefix(HOME_URL))
        return (
            f'<a href="{href}" data-ru="{page.number} · {escape(ru)}">'
            f"{page.number} · {escape(en, quote=False)}</a>"
        )

    rows = [
        before,
        '<section id="experiments">',
        '  <div class="latest">',
        '    <span class="label" data-ru="Последний эксперимент">Latest experiment</span>',
        f"    {link(ordered[0])}",
        "  </div>",
    ]
    count = len(ordered) - 1
    if count:
        rows.extend(
            [
                "  <details>",
                f'    <summary data-ru="Предыдущие эксперименты ({count})">Previous experiments ({count})</summary>',
                '    <div class="experiment-list">',
                *(f"      {link(page)}" for page in ordered[1:]),
                "    </div>",
                "  </details>",
            ]
        )
    return "\n".join([*rows, "</section>", after])


def stamp_assets(staged, docs, pages):
    """Version the rendered homepage and numbered labs, including their data."""
    home = staged / "index.html"
    html = home.read_bytes()
    if ASSET_MARKER.encode() not in html:
        return

    # The closest lab index owns its files. A standalone tool can be nested
    # below a numbered experiment, or contain another experiment itself.
    owners = {p.folder.relative_to(docs): bool(p.number) for p in pages.values()}

    def tracked(relative):
        if relative.parts[0] == "lab":
            return next((owners[p] for p in relative.parents if p in owners), True)
        if len(relative.parts) == 1:
            return relative.name == "index.html" or relative.suffix != ".html"
        return relative.parts[0] == "assets"

    digest = hashlib.sha256()
    for path in sorted(staged.rglob("*")):
        relative = path.relative_to(staged)
        if path.is_file() and tracked(relative):
            digest.update(relative.as_posix().encode("utf-8") + b"\0")
            with path.open("rb") as file:
                digest.update(hashlib.file_digest(file, "sha256").digest())
    tag = f'<meta name="benchmark-assets" content="sha256:{digest.hexdigest()}">'
    home.write_bytes(html.replace(ASSET_MARKER.encode(), tag.encode()))


def build(docs, output, translator=None):
    # Always stage a fresh tree so a removed file cannot survive a later deploy.
    if not (docs / "index.html").is_file():
        raise ValueError(f"Missing site homepage in {docs}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "assets"
        pages = {}
        for path in docs.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"Refusing to publish a symlink: {path}")
            if not path.is_file():
                continue
            relative = path.relative_to(docs)
            dest = staged / relative
            dest.parent.mkdir(parents=True, exist_ok=True)
            if relative == Path("index.html"):
                html = path.read_bytes().decode("utf-8")
                if START in html or END in html:
                    pages = lab_pages(docs)
                    html = render_index(html, pages, {}, translator)
                html = html.replace(
                    "<!-- share-benchmark -->", render_share(HOME_POST, HOME_URL)
                )
                dest.write_bytes(html.encode("utf-8"))
            elif relative.parts[0] == "lab" and path.name == "index.html":
                try:
                    html = with_profile(path.read_bytes().decode("utf-8"), relative)
                except ValueError as exc:
                    raise ValueError(f"{path}: {exc}") from exc
                dest.write_bytes(html.encode("utf-8"))
            else:
                shutil.copyfile(path, dest)
        stamp_assets(staged, docs, pages)
        if output.exists():
            output.rename(Path(temp) / "previous")
        staged.rename(output)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as temp:
        build(
            ROOT / "docs",
            ROOT / ".wrangler" / "lab-assets",
            lambda parts: translate(parts, Path(temp)),
        )
