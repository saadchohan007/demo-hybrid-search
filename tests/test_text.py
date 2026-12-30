import unittest

from hybrid_search.text import singular, words


class WordsTest(unittest.TestCase):
    def test_case_accents_and_elisions_disappear(self):
        self.assertEqual(words("L'Été, j'arrose l'ORCHIDÉE"), ["ete", "arrose", "orchidee"])

    def test_curly_apostrophe_works_like_a_straight_one(self):
        self.assertEqual(words("l’eau d’arrosage jusqu’à l’été"), ["eau", "arrosage", "ete"])
        self.assertEqual(words("l'eau d'arrosage jusqu'à l'été"), ["eau", "arrosage", "ete"])

    def test_ligature_is_spelled_out(self):
        self.assertEqual(words("nœud"), ["noeud"])

    def test_plural_and_singular_give_the_same_words(self):
        self.assertEqual(words("les feuilles jaunes"), words("une feuille jaune"))

    def test_three_letter_words_keep_their_final_s(self):
        self.assertEqual(singular("lys"), "lys")
        self.assertEqual(singular("pots"), "pot")

    def test_question_words_stay_because_they_carry_the_intention(self):
        self.assertEqual(words("quand faut-il rempoter ?"), ["quand", "rempoter"])
        self.assertNotEqual(words("quand rempoter"), words("comment rempoter"))

    def test_nothing_left_is_an_empty_list(self):
        self.assertEqual(words("et que ce soit à toi ?"), [])


if __name__ == "__main__":
    unittest.main()
