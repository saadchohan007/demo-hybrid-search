import unittest

from hybrid_search.competition import ALIKE, CLARIFY, KEEP_BOTH, MERGE, find_pairs
from hybrid_search.engine import Engine
from hybrid_search.pages import Page, Passage
from tests import ROOT, sample_engine


def page(path: str, title: str, text: str) -> Page:
    return Page(path, title, (Passage(title, text),))


class SampleSiteTest(unittest.TestCase):
    """The sample site hides six overlaps on purpose. The report has to find them and nothing absurd."""

    @classmethod
    def setUpClass(cls):
        queries = (ROOT / "data" / "target_queries.txt").read_text(encoding="utf-8").splitlines()
        cls.pairs = {frozenset({p.keep.path, p.other.path}): p for p in find_pairs(sample_engine(), queries)}

    def advice(self, first: str, second: str) -> str:
        return self.pairs[frozenset({first, second})].advice

    def test_two_versions_of_the_same_guide_should_merge(self):
        self.assertEqual(self.advice("/guides/arroser-monstera", "/guides/frequence-arrosage-monstera"), MERGE)
        self.assertEqual(self.advice("/guides/feuilles-jaunes", "/guides/pourquoi-feuilles-jaunissent"), MERGE)

    def test_when_and_how_are_two_questions(self):
        self.assertEqual(self.advice("/guides/comment-rempoter", "/guides/quand-rempoter"), CLARIFY)

    def test_a_guide_and_a_shop_page_both_stay(self):
        self.assertEqual(self.advice("/guides/engrais-plantes-vertes", "/boutique/engrais"), KEEP_BOTH)
        self.assertEqual(self.advice("/guides/arroser-cactus", "/boutique/plantes-grasses"), KEEP_BOTH)

    def test_pages_on_other_subjects_are_never_reported(self):
        reported = {path for pair in self.pairs for path in pair}
        for name in ("/guides/cochenilles", "/infos/livraison", "/guides/bouturer-pothos", "/guides/humidite-air"):
            self.assertNotIn(name, reported)

    def test_the_page_to_keep_wins_at_least_as_often(self):
        for pair in self.pairs.values():
            wins = sum(row.keep_score > row.other_score for row in pair.queries)
            losses = sum(row.keep_score < row.other_score for row in pair.queries)
            self.assertGreaterEqual(wins, losses)


class RulesTest(unittest.TestCase):
    def setUp(self):
        self.engine = Engine([
            page("/guides/lierre", "Tailler le lierre", "Coupez les tiges longues au printemps."),
            page("/guides/lierre-pot", "Un lierre en pot", "Prenez une jardinière profonde et du terreau."),
            page("/guides/fougere", "La fougère", "Gardez la terre humide."),
        ])

    def test_one_shared_query_is_not_enough_when_the_texts_differ(self):
        self.assertEqual(find_pairs(self.engine, ["lierre"]), [])

    def test_two_shared_queries_are(self):
        pairs = find_pairs(self.engine, ["lierre", "le lierre"])
        self.assertEqual(len(pairs), 1)
        self.assertLess(pairs[0].similarity, ALIKE)
        self.assertEqual(pairs[0].advice, CLARIFY)

    def test_a_query_without_any_result_is_skipped(self):
        self.assertEqual(find_pairs(self.engine, ["zzz", ""]), [])


if __name__ == "__main__":
    unittest.main()
