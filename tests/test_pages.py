import tempfile
import unittest
from pathlib import Path

from hybrid_search.pages import parse_page, read_pages

HTML = """<!doctype html><html><head><title>Le  ficus &amp; ses feuilles</title>
<link rel="canonical" href="https://www.plantes.example/guides/ficus?page=1"></head>
<body><header><nav><h2>Menu</h2><a href="/">Accueil</a></nav></header>
<main><h1>Le ficus</h1><p>Il aime <b>la lumi</b>ère.</p>
<h2>Arrosage</h2><ul><li>eau</li><li>terre</li></ul><script>var x = "piège";</script></main>
<footer>Mentions</footer></body></html>"""


class ParsePageTest(unittest.TestCase):
    def setUp(self):
        self.page = parse_page(HTML, "/fallback")

    def test_title_and_address(self):
        self.assertEqual(self.page.title, "Le ficus & ses feuilles")
        self.assertEqual(self.page.path, "/guides/ficus")
        self.assertEqual(self.page.section, "guides")

    def test_one_passage_per_heading(self):
        self.assertEqual([passage.heading for passage in self.page.passages], ["Le ficus", "Arrosage"])

    def test_inline_tags_do_not_cut_words_and_blocks_do_not_glue_them(self):
        self.assertEqual(self.page.passages[0].text, "Il aime la lumière.")
        self.assertEqual(self.page.passages[1].text, "eau terre")

    def test_menu_footer_and_scripts_are_ignored(self):
        for noise in ("Menu", "Accueil", "Mentions", "piège"):
            self.assertNotIn(noise, self.page.content)

    def test_an_icon_in_a_heading_changes_nothing(self):
        icon = '<svg><title>Goutte</title><path d="M0 0"/></svg>'
        page = parse_page(f"<title>Ficus</title><h2>{icon}Arrosage <span>du ficus</span></h2><p>Peu.</p>", "/ficus")
        self.assertEqual(page.title, "Ficus")
        self.assertEqual((page.passages[0].heading, page.passages[0].text), ("Arrosage du ficus", "Peu."))

    def test_text_before_any_heading_goes_under_the_page_title(self):
        page = parse_page("<title>Pots</title><p>Terre cuite.</p>", "/pots")
        self.assertEqual((page.passages[0].heading, page.passages[0].text), ("Pots", "Terre cuite."))
        self.assertEqual(page.path, "/pots")


class ReadPagesTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)

    def write(self, name: str, html: str) -> None:
        file = self.folder / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(html, encoding="utf-8")

    def test_address_comes_from_the_file_when_there_is_no_canonical(self):
        self.write("guides/lierre.html", "<h1>Lierre</h1>")
        self.assertEqual([page.path for page in read_pages(self.folder)], ["/guides/lierre"])

    def test_same_canonical_address_counts_as_one_page(self):
        canonical = '<link rel="canonical" href="https://www.plantes.example/lierre"><h1>Lierre</h1>'
        self.write("a.html", canonical)
        self.write("b.html", canonical)
        self.assertEqual([page.path for page in read_pages(self.folder)], ["/lierre"])

    def test_empty_pages_are_left_out(self):
        self.write("vide.html", "<title>Vide</title><nav>Menu</nav>")
        self.write("lierre.html", "<h1>Lierre</h1>")
        self.assertEqual([page.path for page in read_pages(self.folder)], ["/lierre"])

    def test_a_folder_without_pages_is_an_error(self):
        with self.assertRaises(FileNotFoundError):
            read_pages(self.folder)


if __name__ == "__main__":
    unittest.main()
