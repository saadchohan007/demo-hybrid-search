"""Shared by the tests: the sample site and one engine, built once."""

from functools import lru_cache
from pathlib import Path

from hybrid_search.engine import Engine
from hybrid_search.pages import read_pages

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT / "data" / "site"


@lru_cache
def sample_engine() -> Engine:
    return Engine(read_pages(SITE))
