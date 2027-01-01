"""Prepare the static Worker assets without changing the experiment sources."""

import re
import shutil
import tempfile
import unicodedata
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import quote, urlencode

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "site"
SHARE = (SITE / "share_x.html").read_text(encoding="utf-8").strip()
LAB_LOCALE = (SITE / "lab_share_locale.html").read_text(encoding="utf-8").strip()
HOME_URL = "https://reliability.kosarevsky.dev/"
HOME_POST = (
    "A refund goes through, but the confirmation never arrives. "
    "Does the AI agent check the status or pay twice?\n\n"
    "Explore tool calls and decisions across 150 simulated store scenarios "
    "in the Agent Reliability Benchmark.\n\nvia @abenchmar"
)
LINK = '<a href="https://x.com/abenchmar" rel="me">@abenchmar on X ↗</a>'
PROFILE = re.compile(
    r"(?:https?:)?//(?:www\.)?(?:x|twitter)\.com/abenchmar/?(?:[?#].*)?", re.I
)


def share_intent(text, url):
    params = urlencode({"text": text, "url": url}, quote_via=quote)
    return "https://x.com/intent/tweet?" + params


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


class LabPage(HTMLParser):
    """Find an insertion point without reformatting inline scripts or markup."""

    def __init__(self, source):
        super().__init__()
        self.source = source
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.in_header = self.in_profile = self.has_share = False
        self.profile_end = None
        self.copy = {}
        self.capture = None
        self.position = self.fallback = None
        self.inert_depth = 0
        self.feed(source)
        self.close()

    def tag_start(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag in ("template", "noscript", "script", "style"):
            self.inert_depth += 1
        if self.inert_depth:
            return
        attrs = dict(attrs)
        if tag == "a":
            self.in_profile = bool(PROFILE.fullmatch((attrs.get("href") or "").strip()))
            if "data-lab-share" in attrs:
                self.has_share = True
        if tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.copy["description"] = [attrs.get("content") or ""]
        if tag in ("h1", "title") and tag not in self.copy:
            self.capture = tag
            self.copy[tag] = []
        if tag == "p" and "h1" in self.copy:
            key = "finding" if attrs.get("id") == "finding" else "intro"
            if key not in self.copy:
                self.capture = key
                self.copy[key] = []
        if tag == "br":
            self.handle_data(" ")
        if tag == "header":
            self.in_header = True
        if self.fallback is None:
            if tag == "body":
                self.fallback = self.tag_start() + len(self.get_starttag_text())
            elif tag in ("main", "h1"):
                self.fallback = self.tag_start()

    def handle_data(self, data):
        if self.capture and not self.inert_depth:
            self.copy[self.capture].append(data)

    def handle_endtag(self, tag):
        if self.inert_depth:
            if tag in ("template", "noscript", "script", "style"):
                self.inert_depth -= 1
            return
        if tag in ("title", "h1", "p"):
            self.capture = None
        if tag == "a" and self.in_profile:
            self.profile_end = self.source.index(">", self.tag_start()) + 1
            self.in_profile = False
        if self.in_header and self.position is None:
            if tag == "a":  # The first link in the lab header is the brand.
                self.position = self.source.index(">", self.tag_start()) + 1
            elif tag == "header":
                self.position = self.tag_start()
        if tag == "header":
            self.in_header = False

    def field(self, key):
        text = " ".join("".join(self.copy.get(key, [])).split())
        # Never suggest extra mentions or links pulled from a page.
        if re.search(r"@|://|www\.", text, re.I):
            return ""
        return unicodedata.normalize("NFC", text)

    def share_post(self, path):
        # Only share the public directory, never a visitor's query, hash or local URL.
        url = HOME_URL + quote(path.parent.as_posix()) + "/"
        headline = self.field("h1") or self.field("title")
        for key in ("finding", "description", "intro", None):
            detail = self.field(key) if key else ""
            if key and (not detail or detail == headline):
                continue
            text = "\n\n".join(filter(None, (headline, detail, "via @abenchmar")))
            # Keep whole findings, including caveats. Allow 23 for t.co and a separator.
            if (headline or detail) and sum(
                1 if ord(c) <= 0x10FF else 2 for c in text
            ) + 24 <= 280:
                break
        else:
            text = "Explore this Agent Reliability Benchmark experiment via @abenchmar"
        return text, url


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


def build(docs, output):
    # Always stage a fresh tree so a removed file cannot survive a later deploy.
    if not (docs / "index.html").is_file():
        raise ValueError(f"Missing site homepage in {docs}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        staged = Path(temp) / "assets"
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
        if output.exists():
            output.rename(Path(temp) / "previous")
        staged.rename(output)


if __name__ == "__main__":
    build(ROOT / "docs", ROOT / ".wrangler" / "lab-assets")
