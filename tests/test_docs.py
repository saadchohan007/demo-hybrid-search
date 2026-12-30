"""The README and the saved reports say exactly what the code computes."""

import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

from hybrid_search.__main__ import main
from hybrid_search.competition import find_pairs
from hybrid_search.evaluation import HYBRID, Question, evaluate, interval, read_questions, share_in_top
from hybrid_search.report import evaluation_report, percent, signed, summary_table, table
from tests import ROOT, SITE, sample_engine


def output_of(*arguments: str) -> str:
    screen = io.StringIO()
    with contextlib.redirect_stdout(screen):
        main(arguments)
    return screen.getvalue()


class ReadmeTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.readme = (ROOT / "README.md").read_text(encoding="utf-8")
        cls.flat = " ".join(cls.readme.split())
        cls.questions = read_questions(ROOT / "data" / "evaluation.csv")
        cls.ranks = evaluate(sample_engine(), cls.questions)

    def test_table_is_the_computed_one(self):
        self.assertIn(summary_table(self.ranks), self.readme)

    def test_figures_in_the_text_are_the_computed_ones(self):
        names = (HYBRID, "BM25 seul", "N-grammes seuls")
        best, bm25, grams = (percent(share_in_top(self.ranks[name], 1)) for name in names)
        gaps = {name: [(a == 1) - (b == 1) for a, b in zip(self.ranks[HYBRID], self.ranks[name])] for name in names[1:]}
        low, high = (signed(bound) for bound in interval(gaps["BM25 seul"]))
        near = interval(gaps["N-grammes seuls"])
        self.assertTrue(near[0] < 0 < near[1])
        synonyms = sum(place == 1 for q, place in zip(self.questions, self.ranks[HYBRID]) if q.kind == "synonyme")
        for sentence in (
            f"en tête pour {best} des requêtes, contre {bm25} avec BM25 seul",
            f"par bootstrap : {low} à {high} points",
            f"{round(100 * sum(gaps['N-grammes seuls']) / len(self.questions))} points d'écart, trop peu pour conclure",
            f"n-grams alone do almost as well ({grams.replace(' ', '')})",
            f"{synonyms} bonnes réponses sur 10",
            f"first for {best.replace(' ', '')} of the queries, against {bm25.replace(' ', '')} for BM25 alone",
            f"{low} to {high} points",
            f"site inventé de {len(sample_engine().pages)} pages",
            f"{len(self.questions)} requêtes de test",
        ):
            self.assertIn(sentence, self.flat)

    def test_examples_given_in_the_text_are_true(self):
        place = {question.query: rank for question, rank in zip(self.questions, self.ranks[HYBRID])}
        self.assertNotEqual(place["fertilisant pour plantes d'appartement"], 1)
        title_only = self.ranks["Titre et adresse seuls"]
        self.assertEqual({p for q, p in zip(self.questions, title_only) if q.kind == "mots exacts"}, {1})

    def test_extract_of_the_competition_report_is_true(self):
        queries = (ROOT / "data" / "target_queries.txt").read_text(encoding="utf-8").splitlines()
        pairs = {frozenset({p.keep.path, p.other.path}): p for p in find_pairs(sample_engine(), queries)}
        rows = re.findall(r"^\| `(/[^`]+)`<br>`(/[^`]+)` \| \*\*([^*]+)\*\*", self.readme, flags=re.M)
        same_guide, two_questions, shop_and_guide = (pairs[frozenset(row[:2])] for row in rows)
        self.assertEqual([same_guide.advice, two_questions.advice, shop_and_guide.advice], [row[2] for row in rows])
        self.assertEqual(len(same_guide.queries), 5)
        self.assertIn("acheter un monstera", [row.query for row in shop_and_guide.queries])
        self.assertIn(f"{len(queries)} requêtes cibles", self.flat)

    def test_example_is_the_real_output(self):
        self.assertIn(output_of("search", "feuilles jaunes monstera"), self.readme)

    def test_links_to_files_work(self):
        for target in re.findall(r"\]\((?!https?://|#)([^)]+)\)", self.readme):
            self.assertTrue((ROOT / target).is_file(), target)


class SavedReportsTest(unittest.TestCase):
    def test_reports_are_up_to_date(self):
        for command, name in (("evaluate", "evaluation.md"), ("compete", "competition.md")):
            with self.subTest(report=name), tempfile.TemporaryDirectory() as folder:
                file = Path(folder) / name
                output_of(command, "--save", str(file))
                saved = (ROOT / "reports" / name).read_text(encoding="utf-8")
                self.assertEqual(file.read_text(encoding="utf-8"), saved, f"{name}: run {command} --save again")


class CommandLineTest(unittest.TestCase):
    def test_top_limits_the_number_of_pages(self):
        shown = output_of("search", "cactus", "--top", "1")
        self.assertIn("1. /guides/arroser-cactus", shown)
        self.assertNotIn("2. ", shown)

    def test_a_query_without_answer_says_so(self):
        self.assertIn("Aucune page", output_of("search", "zzz"))

    def test_the_sample_note_only_appears_on_the_sample_site(self):
        self.assertIn("inventées pour cette démonstration", output_of("compete"))
        self.assertNotIn("inventées", output_of("--site", str(SITE / "guides"), "compete"))

    def test_a_wrong_folder_stops_with_a_message(self):
        errors = io.StringIO()
        with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as stop:
            main(["--site", str(ROOT / "nowhere"), "compete"])
        self.assertEqual(stop.exception.code, 2)
        self.assertIn("aucune page .html", errors.getvalue())


class TableTest(unittest.TestCase):
    def test_no_empty_table_when_every_query_succeeds(self):
        question = Question("cochenilles", "mots exacts", frozenset({"/guides/cochenilles"}))
        report = evaluation_report(sample_engine(), [question])
        self.assertTrue(report.rstrip().endswith("Aucune."))

    def test_text_left_figures_right_and_pipes_escaped(self):
        self.assertEqual(
            table(["Nom", "Total"], [["a|b", "3"]]),
            "| Nom | Total |\n| :-- | --: |\n| a\\|b | 3 |",
        )


if __name__ == "__main__":
    unittest.main()
