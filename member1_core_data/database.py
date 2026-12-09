"""Database & data storage.

SQLite storage for notes (+ their keywords) and citations, and the logic that
decides WHERE the data lives (beside app.py, beside the .exe, or in
%LOCALAPPDATA% as a fallback).

Tables
    notes     (id, title, content, keywords)
    citations (id, note_id -> notes.id ON DELETE CASCADE, source_type, authors(JSON),
               year, title, container, volume, issue, pages, publisher, doi, url)
"""
import os
import sys
import sqlite3
import tempfile


class DatabaseManager:
    def __init__(self, db_name="research_notes.db"):
        self.db_name = db_name
        self.init_db()

    def get_connection(self):
        conn = sqlite3.connect(self.db_name)
        conn.execute("PRAGMA foreign_keys = ON")   # needed for ON DELETE CASCADE
        return conn

    def init_db(self):
        try:
            conn = self.get_connection()
            try:
                with conn:
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS notes (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            title TEXT NOT NULL,
                            content TEXT
                        )
                    """)
                    # Migration: databases made by the Part 1 prototype have no keywords column.
                    columns = [row[1] for row in conn.execute("PRAGMA table_info(notes)")]
                    if "keywords" not in columns:
                        conn.execute("ALTER TABLE notes ADD COLUMN keywords TEXT DEFAULT ''")

                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS citations (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            note_id INTEGER NOT NULL REFERENCES notes(id) ON DELETE CASCADE,
                            source_type TEXT NOT NULL,
                            authors TEXT,
                            year TEXT,
                            title TEXT,
                            container TEXT,
                            volume TEXT,
                            issue TEXT,
                            pages TEXT,
                            publisher TEXT,
                            doi TEXT,
                            url TEXT
                        )
                    """)
            finally:
                conn.close()
        except Exception as e:
            print(f"Database Error: {e}")

    # ---- notes ---------------------------------------------------------
    def add_note(self, title, content, keywords=""):
        conn = self.get_connection()
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO notes (title, content, keywords) VALUES (?, ?, ?)",
                    (title, content, keywords),
                )
                return cursor.lastrowid
        finally:
            conn.close()

    def update_note(self, note_id, title, content, keywords=""):
        conn = self.get_connection()
        try:
            with conn:
                conn.execute(
                    "UPDATE notes SET title = ?, content = ?, keywords = ? WHERE id = ?",
                    (title, content, keywords, note_id),
                )
        finally:
            conn.close()

    def get_all_notes(self, search_text=""):
        """Return [(id, title)] newest first. Search looks in title, content AND keywords."""
        conn = self.get_connection()
        try:
            search_text = search_text.strip()
            if search_text:
                # Escape LIKE wildcards so a typed % or _ is searched literally.
                escaped = search_text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                pattern = f"%{escaped}%"
                rows = conn.execute(
                    "SELECT id, title FROM notes "
                    "WHERE title LIKE ? ESCAPE '\\' OR content LIKE ? ESCAPE '\\' "
                    "OR keywords LIKE ? ESCAPE '\\' ORDER BY id DESC",
                    (pattern, pattern, pattern),
                )
            else:
                rows = conn.execute("SELECT id, title FROM notes ORDER BY id DESC")
            return rows.fetchall()
        finally:
            conn.close()

    def get_note(self, note_id):
        """Return (title, content, keywords) or None."""
        conn = self.get_connection()
        try:
            return conn.execute(
                "SELECT title, content, COALESCE(keywords, '') FROM notes WHERE id = ?",
                (note_id,),
            ).fetchone()
        finally:
            conn.close()

    def delete_note(self, note_id):
        """Delete a note; its citations are removed by ON DELETE CASCADE."""
        conn = self.get_connection()
        try:
            with conn:
                conn.execute("DELETE FROM notes WHERE id = ?", (note_id,))
        finally:
            conn.close()


def get_data_directory():
    """Use a portable folder beside the EXE when writable; otherwise use LocalAppData."""
    if not getattr(sys, "frozen", False):
        # project root = the folder that holds main.py (parent of the member folders)
        return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

    exe_dir = os.path.dirname(os.path.abspath(sys.executable))
    try:
        # Test whether the portable application folder is writable.
        fd, test_path = tempfile.mkstemp(prefix=".rpo_write_test_", dir=exe_dir)
        os.close(fd)
        os.remove(test_path)
        return exe_dir
    except OSError:
        base = os.environ.get("LOCALAPPDATA") or os.path.expanduser("~")
        data_dir = os.path.join(base, "ResearchPaperOrganizer")
        os.makedirs(data_dir, exist_ok=True)
        return data_dir
