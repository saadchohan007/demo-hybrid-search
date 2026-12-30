"""Find the pages of a site that compete for the same query."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from itertools import combinations

from .engine import Engine
from .pages import Page
from .signals import SpellingSignal

# Both limits were set by hand on this small site. Set them again on a real one.
CLOSE = 0.85  # a page competes when it reaches this share of the best score
ALIKE = 0.35  # above this similarity, two pages say nearly the same thing

MERGE, KEEP_BOTH, CLARIFY = "Fusionner", "Garder les deux", "Préciser"


@dataclass(frozen=True)
class SharedQuery:
    query: str
    keep_score: float
    other_score: float


@dataclass(frozen=True)
class Pair:
    keep: Page  # comes out ahead at least as often as the other
    other: Page
    similarity: float
    queries: tuple[SharedQuery, ...]

    @property
    def advice(self) -> str:
        """A lead for a person to check, not a decision."""
        if self.keep.section != self.other.section:
            return KEEP_BOTH  # a guide informs, a shop page sells: two intentions
        return MERGE if self.similarity >= ALIKE else CLARIFY


def find_pairs(engine: Engine, queries: Sequence[str]) -> list[Pair]:
    """Pairs that are close on two queries or more, or on one query if their texts are alike."""
    shared: dict[tuple[Page, Page], list[tuple[str, float, float]]] = defaultdict(list)
    for query in queries:
        results = engine.search(query)
        close = [result for result in results if result.score >= CLOSE * results[0].score]
        for left, right in combinations(sorted(close, key=lambda result: result.page.path), 2):
            shared[left.page, right.page].append((query, left.score, right.score))

    texts = SpellingSignal([page.content for page in engine.pages])
    position = {page.path: index for index, page in enumerate(engine.pages)}
    pairs = []
    for (left, right), found in shared.items():
        similarity = texts.similarity(position[left.path], position[right.path])
        if len(found) < 2 and similarity < ALIKE:
            continue
        lead = sum((first > second) - (first < second) for _, first, second in found)
        if lead < 0:
            left, right, found = right, left, [(query, second, first) for query, first, second in found]
        pairs.append(Pair(left, right, similarity, tuple(SharedQuery(*row) for row in found)))

    def urgency(pair: Pair) -> tuple[int, int, str, str]:
        return [MERGE, CLARIFY, KEEP_BOTH].index(pair.advice), -len(pair.queries), pair.keep.path, pair.other.path

    return sorted(pairs, key=urgency)
