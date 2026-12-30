"""Three independent ways to score a passage against a query.

Each signal is built once from a list of texts, then gives one score per text for any query.
"""

from __future__ import annotations

import math
from collections import Counter, defaultdict
from collections.abc import Sequence

from .text import words


class WordSignal:
    """BM25: exact words. Rare words count more, repeats count less and less, long passages are held back."""

    def __init__(self, texts: Sequence[str], k1: float = 1.2, b: float = 0.75) -> None:
        documents = [words(text) for text in texts]
        average = sum(len(document) for document in documents) / len(documents) or 1.0
        found_in = Counter(word for document in documents for word in dict.fromkeys(document))
        self._size = len(documents)
        self._weights: dict[str, dict[int, float]] = defaultdict(dict)
        for index, document in enumerate(documents):
            length = 1 - b + b * len(document) / average
            for word, count in Counter(document).items():
                rarity = math.log(1 + (self._size - found_in[word] + 0.5) / (found_in[word] + 0.5))
                self._weights[word][index] = rarity * count * (k1 + 1) / (count + k1 * length)

    def scores(self, query: str) -> list[float]:
        totals = [0.0] * self._size
        for word in dict.fromkeys(words(query)):
            for index, weight in self._weights.get(word, {}).items():
                totals[index] += weight
        return totals


class SpellingSignal:
    """Character n-grams (TF-IDF, cosine): close spellings.

    "bouturage" and "bouturer" share most of their letters, so this signal survives another ending or a typing
    mistake. It compares letters, not meaning: it does not know that "félin" is a cat.
    """

    def __init__(self, texts: Sequence[str], sizes: Sequence[int] = (3, 4, 5)) -> None:
        self._sizes = sizes
        counts = [Counter(self._grams(text)) for text in texts]
        found_in = Counter(gram for count in counts for gram in count)
        self._rarity = {gram: math.log(1 + len(texts) / found) for gram, found in found_in.items()}
        self._vectors = [self._vector(count) for count in counts]

    def _grams(self, text: str) -> list[str]:
        # The spaces mark where a word starts and ends: the "pot" of " pot " is not the one of " potage ".
        padded = [f" {word} " for word in words(text)]
        return [word[i : i + size] for word in padded for size in self._sizes for i in range(len(word) - size + 1)]

    def _vector(self, count: Counter[str]) -> dict[str, float]:
        """TF-IDF weights scaled to length 1, so that the cosine is a plain sum of products."""
        vector = {gram: (1 + math.log(n)) * self._rarity[gram] for gram, n in count.items() if gram in self._rarity}
        length = math.sqrt(sum(weight * weight for weight in vector.values()))
        return {gram: weight / length for gram, weight in vector.items()}

    @staticmethod
    def _cosine(left: dict[str, float], right: dict[str, float]) -> float:
        return sum(weight * right[gram] for gram, weight in left.items() if gram in right)

    def scores(self, query: str) -> list[float]:
        wanted = self._vector(Counter(self._grams(query)))
        return [self._cosine(wanted, vector) for vector in self._vectors]

    def similarity(self, first: int, second: int) -> float:
        """How alike two of the indexed texts are: 0 for nothing in common, 1 for the same text."""
        return self._cosine(self._vectors[first], self._vectors[second])


class TitleSignal:
    """Share of the query's words found in the title and the address of the page (0 to 1).

    A passage alone often forgets its subject: "Arrosez une fois par semaine" does not say which plant.
    The title gives it back.
    """

    def __init__(self, titles: Sequence[str]) -> None:
        self._titles = [set(words(title)) for title in titles]

    def scores(self, query: str) -> list[float]:
        wanted = set(words(query))
        return [len(wanted & title) / len(wanted) if wanted else 0.0 for title in self._titles]
