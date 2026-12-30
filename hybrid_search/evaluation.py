"""Measure what each signal brings, on queries whose right page is known."""

from __future__ import annotations

import csv
import random
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from .engine import ALL_SIGNALS, SPELLING, TITLE, WORDS, Engine, Result

HYBRID = "Les trois ensemble"
COMPARED = {
    "BM25 seul": (WORDS,),
    "N-grammes seuls": (SPELLING,),
    "Titre et adresse seuls": (TITLE,),
    "BM25 + n-grammes": (WORDS, SPELLING),
    HYBRID: ALL_SIGNALS,
}


@dataclass(frozen=True)
class Question:
    query: str
    kind: str
    expected: frozenset[str]  # any of these pages is a right answer


def read_questions(file: Path) -> list[Question]:
    """A CSV file with the columns query, kind, expected (several pages: /one|/two)."""
    with file.open(encoding="utf-8-sig", newline="") as lines:
        reader = csv.DictReader(lines)
        if not {"query", "kind", "expected"} <= set(reader.fieldnames or []):
            raise ValueError(f"{file} : colonnes attendues query,kind,expected")
        questions = [Question(row["query"], row["kind"], frozenset(row["expected"].split("|"))) for row in reader]
    if not questions:
        raise ValueError(f"{file} : aucune requête")
    return questions


def rank(results: Sequence[Result], expected: frozenset[str]) -> int | None:
    """Place of the first right page, or None if it is not found.

    A wrong page with the same score is counted ahead: a signal gets no credit for a tie.
    """
    best = max((result.score for result in results if result.page.path in expected), default=None)
    if best is None:
        return None
    return 1 + sum(result.score >= best for result in results if result.page.path not in expected)


def share_in_top(ranks: Sequence[int | None], top: int) -> float:
    return sum(place is not None and place <= top for place in ranks) / len(ranks)


def mean_reciprocal_rank(ranks: Sequence[int | None]) -> float:
    """1 when the right page is always first, 0.5 when it is always second."""
    return sum(1 / place for place in ranks if place) / len(ranks)


def interval(differences: Sequence[float], draws: int = 5000, seed: int = 2026) -> tuple[float, float]:
    """95 % bootstrap interval of the mean: draw the queries again with replacement, many times."""
    generator = random.Random(seed)
    size = len(differences)
    means = sorted(sum(differences[int(generator.random() * size)] for _ in range(size)) / size for _ in range(draws))
    return means[int(0.025 * draws)], means[int(0.975 * draws) - 1]


def evaluate(engine: Engine, questions: Sequence[Question]) -> dict[str, list[int | None]]:
    """For each combination of signals, the place of the right page for every query."""
    known = {page.path for page in engine.pages}
    missing = sorted({path for question in questions for path in question.expected - known})
    if missing:
        raise ValueError(f"pages attendues absentes du site : {', '.join(missing)}")
    return {
        name: [rank(engine.search(question.query, signals), question.expected) for question in questions]
        for name, signals in COMPARED.items()
    }
