"""Read a folder of HTML pages and cut each page into passages, one per heading."""

from __future__ import annotations

from dataclasses import dataclass
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

# Menus and footers repeat on every page and say nothing about it.
IGNORED = {"script", "style", "svg", "noscript", "template", "nav", "header", "footer", "aside"}
HEADINGS = {"h1", "h2"}
INLINE = {"a", "abbr", "b", "code", "em", "i", "mark", "small", "span", "strong", "sub", "sup", "u"}


@dataclass(frozen=True)
class Passage:
    heading: str
    text: str

    @property
    def content(self) -> str:
        return f"{self.heading} {self.text}"


@dataclass(frozen=True)
class Page:
    path: str
    title: str
    passages: tuple[Passage, ...]

    @property
    def section(self) -> str:
        """First folder of the address: "guides" for /guides/arroser-cactus."""
        return self.path.strip("/").split("/")[0]

    @property
    def content(self) -> str:
        return " ".join([self.title, *(passage.content for passage in self.passages)])


class _Reader(HTMLParser):
    """Collects the title, the canonical address and the passages of one page."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.title = ""
        self.canonical = ""
        self.passages: list[dict[str, str]] = []
        self._ignored = 0  # depth: a menu can sit inside a header
        self._field = "text"  # where the next characters go: "title", "heading" or "text"

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in IGNORED:
            self._ignored += 1
        elif tag == "link":
            values = dict(attrs)
            if (values.get("rel") or "").lower() == "canonical":
                self.canonical = values.get("href") or ""
        elif self._ignored:
            return
        elif tag == "title":
            self._field = "title"
        elif tag in HEADINGS:
            self.passages.append({"heading": "", "text": ""})
            self._field = "heading"
        elif tag not in INLINE:
            self._separate()

    def handle_endtag(self, tag: str) -> None:
        if tag in IGNORED:
            self._ignored = max(0, self._ignored - 1)
        elif self._ignored:
            return
        elif tag == "title" or tag in HEADINGS:
            self._field = "text"
        elif tag not in INLINE:
            self._separate()

    def handle_data(self, data: str) -> None:
        if self._ignored:
            return
        if self._field == "title":
            self.title += data
        elif self.passages:
            self.passages[-1][self._field] += data
        elif data.strip():  # text before any heading
            self.passages.append({"heading": self.title, "text": data})

    def _separate(self) -> None:
        """Two blocks never glue their words together: "<li>eau</li><li>terre</li>"."""
        if self.passages and self._field != "title":
            self.passages[-1][self._field] += " "


def _clean(text: str) -> str:
    return " ".join(text.split())


def parse_page(html: str, fallback_path: str) -> Page:
    reader = _Reader()
    reader.feed(html)
    reader.close()
    passages = tuple(
        Passage(_clean(passage["heading"]), _clean(passage["text"]))
        for passage in reader.passages
        if passage["heading"].strip() or passage["text"].strip()
    )
    path = urlsplit(reader.canonical).path or fallback_path
    return Page(path=path, title=_clean(reader.title), passages=passages)


def read_pages(folder: Path) -> list[Page]:
    """Every .html file under the folder that has some text. Files with the same canonical address count as one page."""
    pages: dict[str, Page] = {}
    for file in sorted(folder.rglob("*.html")):
        fallback = "/" + file.relative_to(folder).with_suffix("").as_posix()
        page = parse_page(file.read_text(encoding="utf-8", errors="replace"), fallback)
        if page.passages:
            pages.setdefault(page.path, page)
    if not pages:
        raise FileNotFoundError(f"aucune page .html dans {folder}")
    return sorted(pages.values(), key=lambda page: page.path)
