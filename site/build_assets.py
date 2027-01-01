"""Prepare the static Worker assets without changing the experiment sources."""

import re
import shutil
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LINK = '<a href="https://x.com/abenchmar" rel="me">@abenchmar on X ↗</a>'
PROFILE = re.compile(
    r"(?:https?:)?//(?:www\.)?(?:x|twitter)\.com/abenchmar/?(?:[?#].*)?", re.I
)


class LabPage(HTMLParser):
    """Find an insertion point without reformatting inline scripts or markup."""

    def __init__(self, source):
        super().__init__()
        self.source = source
        self.lines = [0] + [m.end() for m in re.finditer("\n", source)]
        self.has_profile = self.in_header = False
        self.position = self.fallback = None
        self.inert_depth = 0
        self.feed(source)
        self.close()

    def tag_start(self):
        line, column = self.getpos()
        return self.lines[line - 1] + column

    def handle_starttag(self, tag, attrs):
        if tag in ("template", "noscript"):
            self.inert_depth += 1
        if self.inert_depth:
            return
        if tag == "a" and PROFILE.fullmatch((dict(attrs).get("href") or "").strip()):
            self.has_profile = True
        if tag == "header":
            self.in_header = True
        if self.fallback is None:
            if tag == "body":
                self.fallback = self.tag_start() + len(self.get_starttag_text())
            elif tag in ("main", "h1"):
                self.fallback = self.tag_start()

    def handle_endtag(self, tag):
        if self.inert_depth:
            if tag in ("template", "noscript"):
                self.inert_depth -= 1
            return
        if self.in_header and self.position is None:
            if tag == "a":  # The first link in the lab header is the brand.
                self.position = self.source.index(">", self.tag_start()) + 1
            elif tag == "header":
                self.position = self.tag_start()
        if tag == "header":
            self.in_header = False


def with_profile(source):
    page = LabPage(source)
    if page.has_profile:
        return source
    pos, link = page.position, LINK
    if pos is None:
        pos, link = page.fallback, f"<header>{LINK}</header>"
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
            if relative.parts[0] == "lab" and path.name == "index.html":
                try:
                    html = with_profile(path.read_bytes().decode("utf-8"))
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
