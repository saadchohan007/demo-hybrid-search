import tempfile
import unittest
from pathlib import Path

from hybrid_search.engine import Result
from hybrid_search.evaluation import (
    Question,
    evaluate,
    interval,
    mean_reciprocal_rank,
    rank,
    read_questions,
    share_in_top,
)
from hybrid_search.pages import Page, Passage
from tests import sample_engine


def results(**scores: float) -> list[Result]:
    passage = Passage("", "")
    return [Result(Page(f"/{name}", "", ()), passage, score, {}) for name, score in scores.items()]


class RankTest(unittest.TestCase):
    def test_place_of_the_right_page(self):
        found = results(a=0.9, b=0.8, c=0.1)
        self.assertEqual(rank(found, frozenset({"/a"})), 1)
        self.assertEqual(rank(found, frozenset({"/c"})), 3)

    def test_the_best_of_several_right_pages_counts(self):
        self.assertEqual(rank(results(a=0.9, b=0.8, c=0.1), frozenset({"/b", "/c"})), 2)

    def test_two_right_pages_do_not_push_each_other_down(self):
        self.assertEqual(rank(results(a=0.9, b=0.9), frozenset({"/a", "/b"})), 1)

    def test_a_tie_with_a_wrong_page_is_not_a_win(self):
        self.assertEqual(rank(results(a=0.9, b=0.9, c=0.9), frozenset({"/a"})), 3)

    def test_page_not_found(self):
        self.assertIsNone(rank(results(a=0.9), frozenset({"/z"})))


class MeasuresTest(unittest.TestCase):
    RANKS = [1, 2, None, 4]

    def test_share_in_top(self):
        self.assertEqual(share_in_top(self.RANKS, 1), 0.25)
        self.assertEqual(share_in_top(self.RANKS, 3), 0.5)

    def test_mean_reciprocal_rank(self):
        self.assertEqual(mean_reciprocal_rank(self.RANKS), (1 + 1 / 2 + 0 + 1 / 4) / 4)


class IntervalTest(unittest.TestCase):
    def test_no_spread_when_every_query_agrees(self):
        self.assertEqual(interval([1, 1, 1, 1]), (1, 1))

    def test_balanced_gaps_leave_zero_inside(self):
        low, high = interval([1, -1] * 25)
        self.assertLess(low, 0)
        self.assertGreater(high, 0)

    def test_close_to_the_textbook_interval(self):
        # 20 wins out of 100: mean 0.20, standard error 0.04, so about 0.12 to 0.28.
        low, high = interval([1] * 20 + [0] * 80)
        self.assertAlmostEqual(low, 0.12, delta=0.015)
        self.assertAlmostEqual(high, 0.28, delta=0.015)

    def test_same_seed_same_interval(self):
        gaps = [1, 0, 0, 1, -1, 0, 1]
        self.assertEqual(interval(gaps), interval(gaps))


class QuestionsTest(unittest.TestCase):
    def test_an_expected_page_that_does_not_exist_is_an_error(self):
        with self.assertRaisesRegex(ValueError, "/guides/inconnue"):
            evaluate(sample_engine(), [Question("cactus", "test", frozenset({"/guides/inconnue"}))])

    def test_a_file_that_cannot_be_used_is_an_error(self):
        cases = {
            "requete;page\ncactus;/guides/arroser-cactus\n": "query,kind,expected",
            "query,kind,expected\n": "aucune requête",
        }
        for content, message in cases.items():
            with self.subTest(message=message), tempfile.TemporaryDirectory() as folder:
                file = Path(folder) / "questions.csv"
                file.write_text(content, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, message):
                    read_questions(file)


if __name__ == "__main__":
    unittest.main()
