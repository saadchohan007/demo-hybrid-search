"""Command line: python -m hybrid_search search | evaluate | compete."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from .engine import Engine
from .evaluation import read_questions
from .pages import read_pages
from .report import competition_report, evaluation_report, search_report

DATA = Path(__file__).resolve().parent.parent / "data"
SAMPLE_NOTE = "\n---\n\nPages et requêtes inventées pour cette démonstration.\n"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m hybrid_search", description="Recherche hybride sur un petit site.")
    parser.add_argument("--site", type=Path, default=DATA / "site", help="dossier de pages .html")
    commands = parser.add_subparsers(dest="command", required=True)

    search = commands.add_parser("search", help="les pages et le passage qui répondent à une requête")
    search.add_argument("query", help="la requête, entre guillemets")
    search.add_argument("--top", type=int, default=3, help="nombre de pages à afficher")

    evaluate = commands.add_parser("evaluate", help="ce que chaque signal apporte")
    evaluate.add_argument("--questions", type=Path, default=DATA / "evaluation.csv", help="requêtes et pages attendues")
    evaluate.add_argument("--save", type=Path, help="fichier où écrire le rapport")

    compete = commands.add_parser("compete", help="les pages qui se font concurrence")
    compete.add_argument("--queries", type=Path, default=DATA / "target_queries.txt", help="une requête par ligne")
    compete.add_argument("--save", type=Path, help="fichier où écrire le rapport")
    return parser


def run(options: argparse.Namespace) -> str:
    engine = Engine(read_pages(options.site))
    if options.command == "search":
        return search_report(engine.search(options.query), options.top)
    if options.command == "evaluate":
        report = evaluation_report(engine, read_questions(options.questions))
    else:
        lines = options.queries.read_text(encoding="utf-8-sig").splitlines()
        report = competition_report(engine, [line.strip() for line in lines if line.strip()])
    return report + SAMPLE_NOTE if options.site == DATA / "site" else report


def main(arguments: Sequence[str] | None = None) -> int:
    parser = build_parser()
    options = parser.parse_args(arguments)
    try:
        report = run(options)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    if getattr(options, "save", None):
        options.save.write_text(report, encoding="utf-8", newline="\n")
        print(f"Rapport écrit dans {options.save}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # a Windows pipe still defaults to another encoding
    sys.exit(main())
