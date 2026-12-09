import os
import tempfile
import unittest

from citations import (CitationManager, format_apa, format_in_text, parse_authors, validate)
from database import DatabaseManager

JOURNAL = {"source_type": "journal", "authors": ["Smith, J. A.", "Lee, K."], "year": "2023",
           "title": "Deep learning for notes", "container": "Journal of AI", "volume": "12",
           "issue": "3", "pages": "45-60", "doi": "10.1234/abcd"}


class FormatTests(unittest.TestCase):
    def test_journal_two_authors(self):
        self.assertEqual(
            format_apa(JOURNAL),
            "Smith, J. A., & Lee, K. (2023). Deep learning for notes. Journal of AI, 12(3), 45–60. "
            "https://doi.org/10.1234/abcd")

    def test_journal_italics(self):
        self.assertIn("*Journal of AI*, *12*(3)", format_apa(JOURNAL, italics=True))

    def test_one_and_three_authors(self):
        one = dict(JOURNAL, authors=["Smith, J. A."])
        three = dict(JOURNAL, authors=["A, B.", "C, D.", "E, F."])
        self.assertTrue(format_apa(one).startswith("Smith, J. A. (2023)."))
        self.assertTrue(format_apa(three).startswith("A, B., C, D., & E, F. (2023)."))

    def test_book(self):
        book = {"source_type": "book", "authors": ["Brown, T."], "year": "2020",
                "title": "Writing Well", "publisher": "Penguin"}
        self.assertEqual(format_apa(book, italics=True), "Brown, T. (2020). *Writing Well*. Penguin.")

    def test_website_with_and_without_author(self):
        site = {"source_type": "website", "authors": ["Doe, J."], "year": "2022", "title": "How to cite",
                "container": "Purdue OWL", "url": "https://owl.example/cite"}
        self.assertEqual(format_apa(site), "Doe, J. (2022). How to cite. Purdue OWL. https://owl.example/cite")
        site["authors"] = []
        self.assertTrue(format_apa(site, italics=True).startswith("*How to cite*. (2022)."))

    def test_missing_year_and_optional_fields(self):
        c = {"source_type": "journal", "authors": ["Smith, J."], "title": "Title", "container": "J"}
        self.assertEqual(format_apa(c), "Smith, J. (n.d.). Title. J.")

    def test_doi_preferred_over_url_and_normalised(self):
        c = dict(JOURNAL, doi="https://doi.org/10.1/x", url="https://other")
        self.assertTrue(format_apa(c).endswith("https://doi.org/10.1/x"))
        self.assertNotIn("other", format_apa(c))

    def test_title_with_question_mark_keeps_punctuation(self):
        c = dict(JOURNAL, title="Is it working?")
        self.assertIn("Is it working? Journal of AI", format_apa(c))

    def test_in_text(self):
        self.assertEqual(format_in_text(dict(JOURNAL, authors=["Smith, J. A."])), "(Smith, 2023)")
        self.assertEqual(format_in_text(JOURNAL), "(Smith & Lee, 2023)")
        self.assertEqual(format_in_text(dict(JOURNAL, authors=["A, B.", "C, D.", "E, F."])), "(A et al., 2023)")
        self.assertEqual(format_in_text(dict(JOURNAL, authors=[], year="")), "(Deep learning for notes, n.d.)")

    def test_validate(self):
        self.assertEqual(validate(JOURNAL), [])
        self.assertTrue(validate(dict(JOURNAL, title="")))
        self.assertTrue(validate(dict(JOURNAL, year="20x3")))
        self.assertTrue(validate(dict(JOURNAL, authors=[])))
        self.assertEqual(validate({"source_type": "website", "title": "T"}), [])

    def test_parse_authors(self):
        self.assertEqual(parse_authors("Smith, J.\n\n Lee, K. ; Wu, X."), ["Smith, J.", "Lee, K.", "Wu, X."])


class ManagerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = DatabaseManager(os.path.join(self.tmp.name, "c.db"))
        self.manager = CitationManager(self.db)
        self.note = self.db.add_note("n", "b")

    def tearDown(self):
        self.tmp.cleanup()

    def test_crud(self):
        cid = self.manager.add(self.note, JOURNAL)
        self.assertEqual(self.manager.get(cid)["authors"], ["Smith, J. A.", "Lee, K."])
        self.manager.update(cid, dict(JOURNAL, title="New title"))
        self.assertEqual(self.manager.get(cid)["title"], "New title")
        self.manager.delete(cid)
        self.assertIsNone(self.manager.get(cid))

    def test_sorted_alphabetically_and_per_note(self):
        other = self.db.add_note("other", "")
        self.manager.add(self.note, dict(JOURNAL, authors=["Zed, A."]))
        self.manager.add(self.note, dict(JOURNAL, authors=["Adams, B."]))
        self.manager.add(other, dict(JOURNAL, authors=["Mid, C."]))
        names = [c["authors"][0] for c in self.manager.list_for_note(self.note)]
        self.assertEqual(names, ["Adams, B.", "Zed, A."])

    def test_reference_list_markdown(self):
        self.assertEqual(self.manager.reference_list_markdown(self.note), "")
        self.manager.add(self.note, JOURNAL)
        md = self.manager.reference_list_markdown(self.note)
        self.assertTrue(md.startswith("## References"))
        self.assertIn("*Journal of AI*", md)


class CascadeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.db = DatabaseManager(os.path.join(self.tmp.name, "n.db"))

    def test_deleting_note_deletes_its_citations(self):
        nid = self.db.add_note("T", "B")
        manager = CitationManager(self.db)
        manager.add(nid, {"source_type": "book", "authors": ["A, B."], "title": "X", "year": "2020"})
        self.assertEqual(len(manager.list_for_note(nid)), 1)
        self.db.delete_note(nid)
        conn = self.db.get_connection()
        try:
            self.assertEqual(conn.execute("SELECT COUNT(*) FROM citations").fetchone()[0], 0)
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
