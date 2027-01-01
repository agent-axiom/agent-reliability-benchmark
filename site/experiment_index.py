"""Render the bilingual homepage and validate either version of its lab archive."""

import re
from html import escape, unescape

from lab_pages import HOME_URL, split_index
from translate_ru import validate


def index_summaries(source):
    """Recover published copy for a strict re-render, including the pre-summary site."""
    summaries = {}
    for number, ru, en in re.findall(
        r'<p data-experiment="(\d{3,})" data-ru="([^"<>]+)">([^<>]+)</p>',
        split_index(source)[1],
    ):
        if number in summaries or not re.search("[А-Яа-яЁё]", ru):
            raise ValueError(f"Invalid homepage description for {number}")
        summaries[number] = (unescape(en), unescape(ru))
    return summaries


def render_index(source, pages, ru_titles, translator=None, summaries=None):
    """Render the same bilingual links in the checked-in page and in Wrangler."""
    before, _, after = split_index(source)
    ordered = sorted(
        (p for p in pages.values() if p.number),
        key=lambda p: int(p.number),
        reverse=True,
    )
    if not ordered:
        return before + "\n" + after
    if summaries is None:
        summaries = index_summaries(source)
    if summaries and any(page.number not in summaries for page in ordered):
        raise ValueError("Incomplete experiment descriptions on the homepage")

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

    def paragraph(page):
        en, ru = summaries[page.number]
        return (
            f'<p data-experiment="{page.number}" data-ru="{escape(ru)}">'
            f"{escape(en, quote=False)}</p>"
        )

    def archived(page):
        if not summaries:
            return f"      {link(page)}"
        return f"      <div>{link(page)}\n        {paragraph(page)}</div>"

    rows = [
        before,
        '<section id="experiments">',
        '  <div class="latest">',
        '    <span class="label" data-ru="Последний эксперимент">Latest experiment</span>',
        f"    {link(ordered[0])}",
    ]
    if summaries:
        rows.append(
            '    <label class="show-descriptions"><input type="checkbox"> '
            '<span data-ru="Показать описания">Show descriptions</span></label>'
        )
        rows.append(f"    {paragraph(ordered[0])}")
    rows.append("  </div>")
    count = len(ordered) - 1
    if count:
        rows.extend(
            [
                "  <details>",
                f'    <summary data-ru="Предыдущие эксперименты ({count})">Previous experiments ({count})</summary>',
                '    <div class="experiment-list">',
                *(archived(page) for page in ordered[1:]),
                "    </div>",
                "  </details>",
            ]
        )
    return "\n".join([*rows, "</section>", after])
