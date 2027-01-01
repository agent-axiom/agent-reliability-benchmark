"""Extract metric definitions from authored sources only, never replay output."""

import hashlib
import json
import re
from html.parser import HTMLParser


class _MetricPage(HTMLParser):
    blocks = {"p", "li", "dt", "dd", "div", "section", "h1", "h2", "h3", "h4", "br"}
    skip = {"script", "style", "template", "noscript", "pre", "nav", "footer"}
    void = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "source",
        "track",
        "wbr",
    }

    def __init__(self, source):
        super().__init__()
        self.ignored = []
        self.parts = []
        self.blocks_en = []
        self.blocks_ru = []
        self.feed(source)
        self.close()
        self.flush()

    def flush(self):
        if self.parts:
            self.blocks_en.append("".join(self.parts))
            self.parts.clear()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if (
            self.ignored
            or tag in self.skip
            or "hidden" in attrs
            or attrs.get("id") == "finding"
        ):
            if tag not in self.void:
                self.ignored.append(tag)
            return
        if tag in self.blocks:
            self.flush()
        if tag == "meta" and (attrs.get("name") or "").lower() == "description":
            self.blocks_en.append(attrs.get("content") or "")
        if tag in self.blocks or tag == "meta":
            self.blocks_ru.append(attrs.get("data-ru") or "")

    def handle_endtag(self, tag):
        if self.ignored:
            if tag == self.ignored[-1]:
                self.ignored.pop()
        elif tag in self.blocks:
            self.flush()

    def handle_data(self, data):
        if not self.ignored:
            self.parts.append(data)


_METRIC_LABEL = re.compile(
    r"^(?:(?:the )?(?P<label>(?:(?:primary|secondary|main) )?(?:metric|measure|outcome)"
    r"|(?:(?:основная|главная|целевая|дополнительная|вторичная) )?метрика)"
    r"(?:\s*(?:[:=—–-]|\bis\b)\s*|$)"
    r"|(?:we (?:measure|report|compute|calculate)|(?:this |the )?(?:experiment|study) measures"
    r"|(?:мы )?(?:измеряем|считаем|вычисляем)|(?:в )?эксперименте? измеря(?:ем|ется|ет))\s+)",
    re.I,
)

# Introductory verbs also occur in ordinary narrative. Require a quantitative
# term in that case. Explicit metric labels are always checked in full.
_QUANTITATIVE = re.compile(
    r"^(?:the )?(?:mean|average|weighted|median|mae|rmse|root mean|p\d{1,3}|percentile"
    r"|\d+(?:st|nd|rd|th|-й|-ый)? (?:percentile|перцентиль)|success rate|pass rate"
    r"|percentage|percent|rate|share|fraction|proportion|count|number|ratio|sum|total"
    r"|min(?:imum)?|max(?:imum)?|средн\w+|медиан\w+|дол[яю]|процент|число|количество"
    r"|сумм[ау]|отношение|минимум|максимум)\b",
    re.I,
)


def _metric_markdown(source):
    """Join wrapped paragraphs and omit comments, code samples and block quotes."""
    fence = None
    parts = []
    for line in re.sub(r"<!--.*?(?:-->|\Z)", "", source, flags=re.S).splitlines():
        if not fence and line.startswith(("    ", "\t")):
            continue
        fence_mark = re.match(r"^ *(~{3,}|\x60{3,})", line)
        if fence:
            if line.strip().startswith(fence):
                fence = None
            continue
        if fence_mark:
            fence = fence_mark[1]
        block = re.match(r"^ *(?:#{1,6}|[-+*]|\d+\.)\s+", line)
        if not line.strip() or block or fence or line.lstrip().startswith(">"):
            if parts:
                yield " ".join(parts)
                parts.clear()
            if not block:
                continue
            line = line[block.end() :]
        line = re.sub(r"^\*\*([^*]+?)\*\*", r"\1", line.strip())
        if parts and _METRIC_LABEL.match(line):
            yield " ".join(parts)
            parts.clear()
        if block and block[0].lstrip().startswith("#"):
            yield line
        else:
            parts.append(line)
    if parts:
        yield " ".join(parts)


def _metric_statements(blocks):
    pending = None
    after_metric = False
    for block in blocks:
        ambiguous_spaces = any(
            re.search(r"\s{2,}", quoted[0])
            for quoted in re.finditer(r"""(["'\x60])[^"'\x60\n]*\1""", block)
        )
        block = " ".join(block.split())
        for sentence in re.split(r"(?<=[.!?])\s+", block):
            if not sentence:
                continue
            match = _METRIC_LABEL.match(sentence)
            if after_metric and re.match(
                r"^(?:only include|include only|exclude|filter|group by|only use|ignore|"
                r"учитыва(?:ть|ем) только|исключ\w+|группир\w+)\b",
                sentence,
                re.I,
            ):
                raise ValueError(
                    "Put all filters and groups in the same metric sentence"
                )
            after_metric = False
            if match:
                label = (match["label"] or "").lower()
                sentence = sentence[match.end() :].strip()
                if not label and not _QUANTITATIVE.match(sentence):
                    continue
                pending = (
                    "secondary"
                    if label.startswith(("secondary", "вторичная", "дополнительная"))
                    else "primary"
                )
            if pending and sentence:
                if ambiguous_spaces:
                    raise ValueError("Ambiguous spacing in quoted metric text")
                yield pending, sentence.removesuffix(".").strip()
                pending = None
                after_metric = True
    if pending:
        raise ValueError("Missing metric definition after heading")


def description_files(folder, experiment):
    return (folder / "index.html", experiment / "PROTOCOL.md", experiment / "README.md")


def _description_groups(folder, experiment):
    for path in description_files(folder, experiment):
        if path.is_symlink() or path.parent.is_symlink():
            raise ValueError(f"Unsafe metric source: {path.name}")
        if not path.exists() and path.suffix == ".md":
            continue
        if not path.is_file() or path.stat().st_size > 2_000_000:
            raise ValueError(f"Missing or oversized metric source: {path.name}")
        source = path.read_text(encoding="utf-8")
        if path.suffix == ".md":
            blocks = [_metric_markdown(source)]
        else:
            page = _MetricPage(source)
            blocks = [page.blocks_en, page.blocks_ru]
        for group in blocks:
            yield path.name, group


def description_snapshot(folder, experiment):
    """Fingerprint only declarations. Adding/removing a protocol is also observable."""
    statements = set()
    for source, group in _description_groups(folder, experiment):
        for role, body in _metric_statements(group):
            statements.add((source, role, body))
            if len(statements) > 32 or len(body) > 800:
                raise ValueError("Too many or oversized metric definitions")
    statements = sorted(statements)
    encoded = json.dumps(statements, separators=(",", ":")).encode()
    return statements, hashlib.sha256(encoded).hexdigest()


def inference_context(folder, experiment, statements):
    """Track exactly the evidence offered to the fallback, including unlabelled prose."""
    if statements:
        passages = [(source, body) for source, _, body in statements]
    else:
        passages = list(
            dict.fromkeys(
                (source, " ".join(block.split()))
                for source, group in _description_groups(folder, experiment)
                for block in group
                if block.strip()
            )
        )
    encoded = json.dumps(passages, separators=(",", ":")).encode()
    return passages, hashlib.sha256(encoded).hexdigest()
