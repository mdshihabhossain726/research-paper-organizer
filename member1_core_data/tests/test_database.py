import os
import sqlite3
import tempfile
import unittest

from database import DatabaseManager


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.tmp.name, "t.db")
        self.db = DatabaseManager(self.path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_add_and_get(self):
        nid = self.db.add_note("Title", "Body", "a, b")
        self.assertEqual(self.db.get_note(nid), ("Title", "Body", "a, b"))

    def test_update(self):
        nid = self.db.add_note("T", "B")
        self.db.update_note(nid, "T2", "B2", "k")
        self.assertEqual(self.db.get_note(nid), ("T2", "B2", "k"))

    def test_delete(self):
        nid = self.db.add_note("T", "B")
        self.db.delete_note(nid)
        self.assertIsNone(self.db.get_note(nid))

    def test_list_newest_first(self):
        a = self.db.add_note("first", "")
        b = self.db.add_note("second", "")
        self.assertEqual([n[0] for n in self.db.get_all_notes()], [b, a])

    def test_search_title_content_keywords(self):
        self.db.add_note("Alpha", "nothing", "")
        self.db.add_note("Beta", "contains needle", "")
        self.db.add_note("Gamma", "x", "bias, fairness")
        self.assertEqual([t for _i, t in self.db.get_all_notes("alpha")], ["Alpha"])
        self.assertEqual([t for _i, t in self.db.get_all_notes("needle")], ["Beta"])
        self.assertEqual([t for _i, t in self.db.get_all_notes("fairness")], ["Gamma"])

    def test_search_wildcards_are_literal(self):
        self.db.add_note("100% sure", "")
        self.db.add_note("plain", "")
        self.assertEqual([t for _i, t in self.db.get_all_notes("%")], ["100% sure"])
        self.assertEqual(self.db.get_all_notes("_"), [])

    def test_missing_note(self):
        self.assertIsNone(self.db.get_note(999))

    def test_old_database_is_migrated(self):
        old = os.path.join(self.tmp.name, "old.db")
        conn = sqlite3.connect(old)
        conn.execute("CREATE TABLE notes (id INTEGER PRIMARY KEY AUTOINCREMENT, title TEXT NOT NULL, content TEXT)")
        conn.execute("INSERT INTO notes (title, content) VALUES ('legacy', 'text')")
        conn.commit()
        conn.close()
        db = DatabaseManager(old)
        self.assertEqual(db.get_note(1), ("legacy", "text", ""))
        db.update_note(1, "legacy", "text", "kw")
        self.assertEqual(db.get_note(1)[2], "kw")


if __name__ == "__main__":
    unittest.main()
