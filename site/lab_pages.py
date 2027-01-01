"""Shared parsing and numbering for the lab, homepage and both READMEs."""

import re
import unicodedata
from html.parser import HTMLParser
from urllib.parse import quote, urlencode, urljoin, urlsplit

HOME_URL = "https://reliability.kosarevsky.dev/"
LINK = '<a href="https://x.com/abenchmar" rel="me">@abenchmar on X ↗</a>'
PROFILE = re.compile(
    r"(?:https?:)?//(?:www\.)?(?:x|twitter)\.com/abenchmar/?(?:[?#].*)?", re.I
)


def share_intent(text, url):
    params = urlencode({"text": text, "url": url}, quote_via=quote)
    return "https://x.com/intent/tweet?" + params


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


NUMBER = re.compile(r"^(?:(?:Experiment|Эксперимент)\s+)?(\d{3,})\s*·\s*(.+)$", re.I)
TITLE_ID = re.compile(r"\s*[·|—-]\s*(?:Agent Anvil|Experiment)\s+(\d{3,})$", re.I)
START = "<!-- experiments -->"
END = "<!-- /experiments -->"


def split_index(source):
    if (
        source.count(START) != 1
        or source.count(END) != 1
        or source.index(START) > source.index(END)
    ):
        raise ValueError("Expected one matched pair of experiment markers")
    before, rest = source.split(START)
    body, after = rest.split(END)
    return before + START, body, END + after


class HomeLabels(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.labels = {}
        self.url = None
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
                self.url = HOME_URL + url.path.lstrip("/")
                self.labels[self.url] = ("", label)

    def handle_data(self, data):
        if self.url:
            en, ru = self.labels[self.url]
            self.labels[self.url] = (en + data, ru)

    def handle_endtag(self, tag):
        if tag == "a":
            self.url = None


class Experiment(LabPage):
    """Only use identifiers from the experiment header, title or home navigation."""

    def __init__(self, path, docs, labels):
        self.ids = set()
        super().__init__(path.read_text(encoding="utf-8"))
        self.folder = path.parent
        text, self.url = self.share_post(path.relative_to(docs))
        self.intent = share_intent(text, self.url)
        self.en_label, self.ru_label = labels.get(self.url, ("", ""))
        self.en_label = " ".join(self.en_label.split()).rstrip(" →↗")
        self.title = self.field("h1") or TITLE_ID.sub("", self.field("title"))
        title = TITLE_ID.search(self.field("title"))
        if title:
            self.ids.add(title[1])
        for attr in ("en_label", "ru_label"):
            label = NUMBER.match(getattr(self, attr))
            if label:
                self.ids.add(label[1])
                setattr(self, attr, label[2])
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


def lab_pages(docs):
    if (docs / "index.html").is_symlink() or (docs / "lab").is_symlink():
        raise ValueError("Unsafe homepage or lab directory")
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
    return pages
