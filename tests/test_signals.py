import math
import unittest

from hybrid_search.signals import SpellingSignal, TitleSignal, WordSignal


class WordSignalTest(unittest.TestCase):
    def test_same_result_as_the_bm25_formula_worked_out_by_hand(self):
        # 3 texts of 2, 3 and 1 words: 2 words on average. "pot" is in 2 texts out of 3.
        signal = WordSignal(["pot terre", "pot pot eau", "soleil"])
        rarity = math.log(1 + (3 - 2 + 0.5) / (2 + 0.5))  # ln(1.6)
        first = rarity * 1 * 2.2 / (1 + 1.2 * (0.25 + 0.75 * 2 / 2))  # = ln(1.6)
        second = rarity * 2 * 2.2 / (2 + 1.2 * (0.25 + 0.75 * 3 / 2))  # = ln(1.6) x 4.4 / 3.65
        scores = signal.scores("pot")
        self.assertAlmostEqual(first, 0.4700, places=4)
        self.assertAlmostEqual(second, 0.5666, places=4)
        self.assertAlmostEqual(scores[0], first)
        self.assertAlmostEqual(scores[1], second)
        self.assertEqual(scores[2], 0.0)

    def test_a_rare_word_counts_more_than_a_common_one(self):
        signal = WordSignal(["pot cactus", "pot lierre", "pot ficus"])
        self.assertGreater(signal.scores("cactus")[0], signal.scores("pot")[0])

    def test_a_long_text_needs_more_matches(self):
        short, long = WordSignal(["cactus eau", "cactus eau terre sable lumière fenêtre"]).scores("cactus")
        self.assertGreater(short, long)

    def test_repeating_a_word_in_the_query_changes_nothing(self):
        signal = WordSignal(["pot terre", "soleil"])
        self.assertEqual(signal.scores("pot pot pot"), signal.scores("pot"))

    def test_unknown_words_and_empty_queries_score_zero(self):
        signal = WordSignal(["pot terre", "soleil"])
        self.assertEqual(signal.scores("fusée"), [0.0, 0.0])
        self.assertEqual(signal.scores(""), [0.0, 0.0])


class SpellingSignalTest(unittest.TestCase):
    TEXTS = ["Bouturer un pothos", "Arroser un monstera", "Choisir un engrais"]

    def test_finds_another_form_of_the_word_where_bm25_finds_nothing(self):
        self.assertEqual(WordSignal(self.TEXTS).scores("bouturage"), [0.0, 0.0, 0.0])
        scores = SpellingSignal(self.TEXTS).scores("bouturage")
        self.assertEqual(max(scores), scores[0])
        self.assertGreater(scores[0], 0.2)

    def test_survives_a_typing_mistake(self):
        scores = SpellingSignal(self.TEXTS).scores("monsterra")
        self.assertEqual(scores.index(max(scores)), 1)

    def test_similarity_goes_from_zero_to_one_and_works_both_ways(self):
        signal = SpellingSignal(["pot percé", "pot percé", "lumière", "pot de terre"])
        self.assertAlmostEqual(signal.similarity(0, 1), 1.0)
        self.assertEqual(signal.similarity(0, 2), 0.0)
        self.assertAlmostEqual(signal.similarity(0, 3), signal.similarity(3, 0))
        self.assertTrue(0 < signal.similarity(0, 3) < 1)

    def test_unknown_letters_score_zero(self):
        self.assertEqual(SpellingSignal(self.TEXTS).scores("zzz"), [0.0, 0.0, 0.0])


class TitleSignalTest(unittest.TestCase):
    def test_share_of_the_query_found_in_the_title(self):
        signal = TitleSignal(["Arroser un monstera /guides/arroser-monstera", "Cactus"])
        self.assertEqual(signal.scores("arroser un cactus"), [0.5, 0.5])
        self.assertEqual(signal.scores("arroser monstera"), [1.0, 0.0])

    def test_empty_query(self):
        self.assertEqual(TitleSignal(["Cactus"]).scores("et à toi ?"), [0.0])


if __name__ == "__main__":
    unittest.main()
