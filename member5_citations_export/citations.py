"""APA (7th edition) citation generation + citation metadata storage.

`format_apa` / `format_in_text` are pure Python (no GUI).

A citation is a plain dict:
    {"id": int|None, "note_id": int,
     "source_type": "journal" | "book" | "website",
     "authors": ["Smith, J. A.", "Lee, K."],      # already in 'Last, F. M.' form
     "year": "2023", "title": "...", "container": "Journal / website name",
     "volume": "", "issue": "", "pages": "", "publisher": "", "doi": "", "url": ""}
"""
import json
import re

SOURCE_TYPES = ("journal", "book", "website")
SOURCE_LABELS = {"journal": "Journal article", "book": "Book", "website": "Website"}
FIELDS = ("source_type", "authors", "year", "title", "container", "volume",
          "issue", "pages", "publisher", "doi", "url")


# ---------------------------------------------------------------- helpers
def _s(value):
    return (value or "").strip()


def _authors(c):
    return [a.strip() for a in (c.get("authors") or []) if a and a.strip()]


def _end(text):
    """Make sure a sentence ends with punctuation."""
    text = text.rstrip()
    return text if text.endswith((".", "?", "!")) else text + "."


def _doi_url(c):
    doi = _s(c.get("doi"))
    if doi:
        doi = re.sub(r"^(https?://)?(dx\.)?doi\.org/", "", doi, flags=re.IGNORECASE)
        return f"https://doi.org/{doi}"
    return _s(c.get("url"))


def _italic(text, italics):
    return f"*{text}*" if italics and text else text


def _author_string(authors):
    """APA reference-list author list."""
    if not authors:
        return ""
    if len(authors) == 1:
        return authors[0]
    if len(authors) <= 20:
        return ", ".join(authors[:-1]) + ", & " + authors[-1]
    return ", ".join(authors[:19]) + ", . . . " + authors[-1]


def _last_name(author):
    return author.split(",")[0].strip()


def _year(c):
    return _s(c.get("year")) or "n.d."


# ------------------------------------------------------------------- APA
def format_apa(c, italics=False):
    """One APA 7 reference. With italics=True, italic parts are wrapped in *...*."""
    kind = _s(c.get("source_type")) or "journal"
    authors = _author_string(_authors(c))
    year = f"({_year(c)})."
    title = _s(c.get("title"))
    container = _s(c.get("container"))
    link = _doi_url(c)

    parts = []
    if kind == "journal":
        parts += [_end(authors) if authors else "", year, _end(title) if title else ""]
        source = _italic(container, italics)
        volume, issue = _s(c.get("volume")), _s(c.get("issue"))
        if volume:
            source += ", " + _italic(volume, italics)
            if issue:
                source += f"({issue})"
        pages = _s(c.get("pages")).replace("--", "–")
        pages = re.sub(r"(?<=\d)\s*-\s*(?=\d)", "–", pages)
        if pages:
            source += f", {pages}"
        if source.strip(", "):
            parts.append(_end(source.strip(", ")))
    elif kind == "book":
        parts += [_end(authors) if authors else "", year,
                  _end(_italic(title, italics)) if title else ""]
        if _s(c.get("publisher")):
            parts.append(_end(_s(c.get("publisher"))))
    else:  # website
        if authors:
            parts += [_end(authors), year, _end(_italic(title, italics)) if title else ""]
        else:                                   # no author: the title moves to the front
            parts += [_end(_italic(title, italics)) if title else "", year]
        if container and container != authors:
            parts.append(_end(container))
    if link:
        parts.append(link)

    text = " ".join(p for p in parts if p)
    return re.sub(r"\s+", " ", text).strip()


def format_in_text(c):
    """In-text citation: (Smith, 2023) / (Smith & Lee, 2023) / (Smith et al., 2023)."""
    authors = [_last_name(a) for a in _authors(c)]
    year = _year(c)
    if not authors:
        words = _s(c.get("title")).split()
        short = " ".join(words[:4]) + ("…" if len(words) > 4 else "")
        return f"({short or 'Anonymous'}, {year})"
    if len(authors) == 1:
        return f"({authors[0]}, {year})"
    if len(authors) == 2:
        return f"({authors[0]} & {authors[1]}, {year})"
    return f"({authors[0]} et al., {year})"


def validate(c):
    """Return a list of human-readable problems (empty list = OK)."""
    problems = []
    if _s(c.get("source_type")) not in SOURCE_TYPES:
        problems.append("Choose a source type.")
    if not _s(c.get("title")):
        problems.append("Title is required.")
    year = _s(c.get("year"))
    if year and not re.fullmatch(r"\d{4}[a-z]?", year) and year.lower() != "n.d.":
        problems.append("Year must be 4 digits (e.g. 2023) or n.d.")
    if not _authors(c) and _s(c.get("source_type")) != "website":
        problems.append("Add at least one author (format: Last, F. M.).")
    return problems


def parse_authors(text):
    """One author per line (or separated by ';') -> list."""
    return [a.strip() for a in re.split(r"[\n;]+", text or "") if a.strip()]


# --------------------------------------------------------------- storage
class CitationManager:
    """CRUD for the `citations` table. `db` is a DatabaseManager."""

    def __init__(self, db):
        self.db = db

    @staticmethod
    def _row_to_dict(row):
        data = dict(zip(("id", "note_id") + FIELDS, row))
        try:
            data["authors"] = json.loads(data["authors"] or "[]")
        except ValueError:
            data["authors"] = []
        for key in FIELDS:
            if key != "authors":
                data[key] = data[key] or ""
        return data

    def add(self, note_id, citation):
        values = [json.dumps(_authors(citation)) if f == "authors" else _s(citation.get(f))
                  for f in FIELDS]
        conn = self.db.get_connection()
        try:
            with conn:
                cur = conn.execute(
                    f"INSERT INTO citations (note_id, {', '.join(FIELDS)}) "
                    f"VALUES (?, {', '.join('?' * len(FIELDS))})", [note_id] + values)
                return cur.lastrowid
        finally:
            conn.close()

    def update(self, citation_id, citation):
        values = [json.dumps(_authors(citation)) if f == "authors" else _s(citation.get(f))
                  for f in FIELDS]
        conn = self.db.get_connection()
        try:
            with conn:
                conn.execute(
                    f"UPDATE citations SET {', '.join(f + ' = ?' for f in FIELDS)} WHERE id = ?",
                    values + [citation_id])
        finally:
            conn.close()

    def delete(self, citation_id):
        conn = self.db.get_connection()
        try:
            with conn:
                conn.execute("DELETE FROM citations WHERE id = ?", (citation_id,))
        finally:
            conn.close()

    def get(self, citation_id):
        conn = self.db.get_connection()
        try:
            row = conn.execute(
                f"SELECT id, note_id, {', '.join(FIELDS)} FROM citations WHERE id = ?",
                (citation_id,)).fetchone()
        finally:
            conn.close()
        return self._row_to_dict(row) if row else None

    def list_for_note(self, note_id):
        """All citations of a note in APA reference-list order (alphabetical)."""
        conn = self.db.get_connection()
        try:
            rows = conn.execute(
                f"SELECT id, note_id, {', '.join(FIELDS)} FROM citations WHERE note_id = ?",
                (note_id,)).fetchall()
        finally:
            conn.close()
        items = [self._row_to_dict(r) for r in rows]
        items.sort(key=lambda c: (format_apa(c).lower(), c["id"]))
        return items

    def reference_strings(self, note_id, italics=False):
        return [format_apa(c, italics=italics) for c in self.list_for_note(note_id)]

    def reference_list_markdown(self, note_id):
        """'## References' + one reference per paragraph ('' when there are none)."""
        refs = self.reference_strings(note_id, italics=True)
        if not refs:
            return ""
        return "## References\n\n" + "\n\n".join(refs) + "\n"
