"""Database & data storage.

SQLite storage for notes (+ their keywords) and citations, and the logic that
decides WHERE the data lives (beside app.py, beside the .exe, or in
%LOCALAPPDATA% as a fallback).

Tables
    users     (id, username UNIQUE NOCASE, display_name, password_hash, salt, iterations,
               failed_attempts, locked_until, created_at)      -> see auth.py
    notes     (id, title, content, keywords, user_id)   user_id = owner (NULL = old note, no owner yet)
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
                    # Migration: notes get an owner when the login system is used.
                    if "user_id" not in columns:
                        conn.execute("ALTER TABLE notes ADD COLUMN user_id INTEGER")
                    conn.execute("""
                        CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            username TEXT NOT NULL UNIQUE COLLATE NOCASE,
                            display_name TEXT NOT NULL,
                            password_hash TEXT NOT NULL,
                            salt TEXT NOT NULL,
                            iterations INTEGER NOT NULL,
                            failed_attempts INTEGER NOT NULL DEFAULT 0,
                            locked_until REAL NOT NULL DEFAULT 0,
                            created_at TEXT NOT NULL
                        )
                    """)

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
    # user_id=None means "no login": every note is visible (old behaviour, used by the tests).
    def add_note(self, title, content, keywords="", user_id=None):
        conn = self.get_connection()
        try:
            with conn:
                cursor = conn.execute(
                    "INSERT INTO notes (title, content, keywords, user_id) VALUES (?, ?, ?, ?)",
                    (title, content, keywords, user_id),
                )
                return cursor.lastrowid
        finally:
            conn.close()

    def update_note(self, note_id, title, content, keywords="", user_id=None):
        conn = self.get_connection()
        try:
            with conn:
                sql, args = "UPDATE notes SET title = ?, content = ?, keywords = ? WHERE id = ?", [title, content, keywords, note_id]
                if user_id is not None:
                    sql, args = sql + " AND user_id = ?", args + [user_id]
                conn.execute(sql, args)
        finally:
            conn.close()

    def get_all_notes(self, search_text="", user_id=None):
        """Return [(id, title)] newest first. Search looks in title, content AND keywords.
        With user_id only that user's notes are returned."""
        conn = self.get_connection()
        try:
            search_text = search_text.strip()
            owner_sql, owner_args = ("", ())
            if user_id is not None:
                owner_sql, owner_args = (" AND user_id = ?", (user_id,))
            if search_text:
                # Escape LIKE wildcards so a typed % or _ is searched literally.
                escaped = search_text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                pattern = f"%{escaped}%"
                rows = conn.execute(
                    "SELECT id, title FROM notes "
                    "WHERE (title LIKE ? ESCAPE '\\' OR content LIKE ? ESCAPE '\\' "
                    "OR keywords LIKE ? ESCAPE '\\')" + owner_sql + " ORDER BY id DESC",
                    (pattern, pattern, pattern) + owner_args,
                )
            else:
                rows = conn.execute("SELECT id, title FROM notes WHERE 1 = 1" + owner_sql + " ORDER BY id DESC", owner_args)
            return rows.fetchall()
        finally:
            conn.close()

    def get_note(self, note_id, user_id=None):
        """Return (title, content, keywords) or None (also None if the note belongs to someone else)."""
        conn = self.get_connection()
        try:
            sql, args = "SELECT title, content, COALESCE(keywords, '') FROM notes WHERE id = ?", [note_id]
            if user_id is not None:
                sql, args = sql + " AND user_id = ?", args + [user_id]
            return conn.execute(sql, args).fetchone()
        finally:
            conn.close()

    def claim_unowned_notes(self, user_id):
        """Give notes made before the login system existed (no owner) to this user."""
        conn = self.get_connection()
        try:
            with conn:
                return conn.execute("UPDATE notes SET user_id = ? WHERE user_id IS NULL", (user_id,)).rowcount
        finally:
            conn.close()

    def delete_note(self, note_id, user_id=None):
        """Delete a note; its citations are removed by ON DELETE CASCADE."""
        conn = self.get_connection()
        try:
            with conn:
                sql, args = "DELETE FROM notes WHERE id = ?", [note_id]
                if user_id is not None:
                    sql, args = sql + " AND user_id = ?", args + [user_id]
                conn.execute(sql, args)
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
