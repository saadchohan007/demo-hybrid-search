import unittest

from hybrid_search.engine import ALL_SIGNALS, SPELLING, WORDS, relative
from tests import sample_engine


class RelativeTest(unittest.TestCase):
    def test_the_best_becomes_one_and_proportions_stay(self):
        self.assertEqual(relative([2.0, 4.0, 0.0]), [0.5, 1.0, 0.0])

    def test_all_zero_stays_zero(self):
        self.assertEqual(relative([0.0, 0.0]), [0.0, 0.0])


class SearchTest(unittest.TestCase):
    def test_gives_the_page_and_the_passage_that_answers(self):
        best = sample_engine().search("attacher la plante à un tuteur en mousse")[0]
        self.assertEqual(best.page.path, "/guides/entretien-monstera")
        self.assertEqual(best.passage.heading, "Un tuteur pour grimper")

    def test_score_is_the_plain_average_of_the_signals(self):
        for result in sample_engine().search("arroser un cactus en hiver"):
            self.assertEqual(tuple(result.details), ALL_SIGNALS)
            self.assertAlmostEqual(result.score, sum(result.details.values()) / 3)
            self.assertTrue(0 < result.score <= 1)

    def test_only_the_chosen_signals_are_used(self):
        result = sample_engine().search("cactus", (WORDS, SPELLING))[0]
        self.assertEqual(tuple(result.details), (WORDS, SPELLING))

    def test_each_page_appears_once_from_best_to_worst(self):
        results = sample_engine().search("feuilles jaunes")
        paths = [result.page.path for result in results]
        self.assertEqual(len(paths), len(set(paths)))
        self.assertEqual([r.score for r in results], sorted((r.score for r in results), reverse=True))

    def test_a_query_that_matches_nothing_returns_nothing(self):
        self.assertEqual(sample_engine().search("zzz"), [])
        self.assertEqual(sample_engine().search(""), [])


if __name__ == "__main__":
    unittest.main()
