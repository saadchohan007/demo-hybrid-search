"""Hybrid search: score every passage with several signals, then rank the pages."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from .pages import Page, Passage
from .signals import SpellingSignal, TitleSignal, WordSignal

WORDS, SPELLING, TITLE = "mots", "orthographe", "titre"
ALL_SIGNALS = (WORDS, SPELLING, TITLE)


@dataclass(frozen=True)
class Result:
    page: Page
    passage: Passage  # the best passage of the page for this query
    score: float  # 0 to 1
    details: dict[str, float]  # the score of each signal


def relative(scores: Sequence[float]) -> list[float]:
    """Bring scores to a 0-1 scale: the best passage gets 1, the others keep their distance to it."""
    best = max(scores, default=0.0)
    return [score / best for score in scores] if best > 0 else [0.0] * len(scores)


class Engine:
    def __init__(self, pages: Sequence[Page]) -> None:
        self.pages = list(pages)
        self._passages = [(page, passage) for page in self.pages for passage in page.passages]
        texts = [passage.content for _, passage in self._passages]
        titles = [f"{page.title} {page.path}" for page, _ in self._passages]
        self._signals = {WORDS: WordSignal(texts), SPELLING: SpellingSignal(texts), TITLE: TitleSignal(titles)}

    def search(self, query: str, signals: Sequence[str] = ALL_SIGNALS) -> list[Result]:
        """Pages from best to worst. The signals all weigh the same, and a page is worth its best passage."""
        columns = {name: self._signals[name].scores(query) for name in signals}
        for name in columns:
            if name != TITLE:  # the title score is already a share between 0 and 1
                columns[name] = relative(columns[name])
        best: dict[str, Result] = {}
        for index, (page, passage) in enumerate(self._passages):
            details = {name: column[index] for name, column in columns.items()}
            score = sum(details.values()) / len(details)
            if score > 0 and (page.path not in best or score > best[page.path].score):
                best[page.path] = Result(page, passage, score, details)
        return sorted(best.values(), key=lambda result: (-result.score, result.page.path))
