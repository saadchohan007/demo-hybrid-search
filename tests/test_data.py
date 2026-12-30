"""The sample data keeps its promises: invented site, honest labels."""

import re
import unittest
from collections import Counter

from hybrid_search.evaluation import read_questions
from hybrid_search.text import words
from tests import ROOT, SITE, sample_engine


class SampleDataTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.questions = read_questions(ROOT / "data" / "evaluation.csv")
        cls.words = {page.path: set(words(page.content)) for page in sample_engine().pages}

    def missing_words(self, question) -> float:
        """Share of the query's words that are absent from the right page (the closest one if there are several)."""
        wanted = set(words(question.query))
        return min(len(wanted - self.words[path]) / len(wanted) for path in question.expected)

    def test_every_address_uses_a_domain_that_cannot_exist(self):
        for file in SITE.rglob("*.html"):
            for host in re.findall(r"https?://([^/\"]+)", file.read_text(encoding="utf-8")):
                self.assertTrue(host.endswith(".example"), f"{file.name}: {host}")

    def test_ten_queries_of_each_form_and_no_repeat(self):
        self.assertEqual(set(Counter(question.kind for question in self.questions).values()), {10})
        self.assertEqual(len({question.query for question in self.questions}), len(self.questions))

    def test_labels_match_the_pages(self):
        for question in self.questions:
            missing = self.missing_words(question)
            with self.subTest(query=question.query, kind=question.kind):
                if question.kind == "mots exacts":
                    self.assertEqual(missing, 0)
                elif question.kind in ("autre forme", "faute de frappe"):
                    self.assertGreater(missing, 0)
                elif question.kind == "synonyme":
                    self.assertGreaterEqual(missing, 0.5)


if __name__ == "__main__":
    unittest.main()
