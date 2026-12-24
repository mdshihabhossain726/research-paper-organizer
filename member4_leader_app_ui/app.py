"""Research Paper Organizer - application core.

ResearchApp ties everything together. It owns the state (current note, unsaved
changes) and the event handlers: notes (new / save / open / delete / search),
keywords, images, citations and export.

    database.py        notes, keywords and citations storage
    keywords.py        automatic keyword extraction
    images.py          copying images into the notes' images/ folder
    citations.py       APA 7 formatting + citation storage
    citation_dialog.py citation manager window
    exporter.py        PDF / DOCX export
    preview.py         Markdown -> HTML live preview
    editor_assist.py   smart editor ('/' suggestions, toolbar, shortcuts)
    ui_builder.py      window layout       theme.py   colors and stylesheet
"""
import os
import re
import sys
import tempfile
import time

from PyQt6.QtWidgets import (
    QApplication, QFileDialog, QInputDialog, QLineEdit, QListWidgetItem, QMainWindow, QMessageBox,
)
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QCloseEvent, QFont

from theme import APP_QSS
from auth import AuthError, AuthManager
from database import DatabaseManager, get_data_directory
from ui_builder import UIBuilderMixin
from preview import PreviewMixin
from keywords import extract_keywords, keywords_from_string, keywords_to_string
from images import import_image, markdown_for_image, IMAGE_FILTER
from citations import CitationManager
from citation_dialog import CitationDialog
from login_dialog import LoginDialog
import exporter


class ResearchApp(UIBuilderMixin, PreviewMixin, QMainWindow):
    def __init__(self, user=None):
        """user = dict from the login window; None = no login (every note visible, used by tests)."""
        super().__init__()
        self.app_dir = get_data_directory()
        os.chdir(self.app_dir)
        self.db = DatabaseManager(os.path.join(self.app_dir, "research_notes.db"))
        self.auth = AuthManager(self.db)
        self.citation_manager = CitationManager(self.db)
        self.user = user
        self.user_id = user["id"] if user else None
        self.logged_out = False
        self.current_note_id = None
        self._references_md = ""
        self._dirty = False

        self.setWindowTitle("Research Paper Organizer" + (f" — {user['display_name']}" if user else ""))
        self.resize(1360, 800)
        self.setMinimumSize(1100, 640)

        self.init_ui()
        self.init_shortcuts()
        self.load_notes_list()
        self._set_dirty(False)

    # --- STATE HELPERS ---

    def _set_dirty(self, dirty):
        self._dirty = dirty
        self._refresh_status()

    def _refresh_status(self):
        words = len(self.editor.toPlainText().split())
        self.word_count_label.setText(f"{words} word{'s' if words != 1 else ''}")
        if self._dirty:
            self.status_info.setText("●  Unsaved changes")
            self.status_info.setStyleSheet("color: #d97706; font-weight: 600;")
        else:
            self.status_info.setText("✓  All changes saved")
            self.status_info.setStyleSheet("")

    def _confirm_discard(self):
        if not self._dirty:
            return True
        choice = QMessageBox.question(
            self, "Unsaved changes",
            "You have unsaved changes. Discard them?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        return choice == QMessageBox.StandardButton.Yes

    def _reset_editor(self):
        self.current_note_id = None
        self._references_md = ""
        self.title_input.clear()
        self.keywords_input.clear()
        self.editor.clear()
        self.notes_list.clearSelection()
        self.update_live_preview()
        self._set_dirty(False)

    def closeEvent(self, a0: QCloseEvent | None) -> None:
        if a0 is None:
            return
        if self._confirm_discard():
            a0.accept()
        else:
            a0.ignore()

    # --- ACCOUNT ---

    def log_out(self):
        """Close this window; main() then shows the login window again."""
        if not self._confirm_discard():
            return
        self._dirty = False
        self.logged_out = True
        self.close()

    def change_password(self):
        if not self.user:
            return
        values = []
        for prompt in ("Current password", "New password (min 6 characters)", "Repeat the new password"):
            text, ok = QInputDialog.getText(self, "Change password", prompt, QLineEdit.EchoMode.Password)
            if not ok:
                return
            values.append(text)
        try:
            self.auth.change_password(self.user_id, values[0], values[1], values[2])
        except AuthError as error:
            QMessageBox.warning(self, "Change password", str(error))
            return
        status_bar = self.statusBar()
        if status_bar is not None:
            status_bar.showMessage("Password changed", 4000)

    # --- NOTES: new / save / open / delete / search ---

    def load_notes_list(self, _search_text=None):
        self.notes_list.clear()
        notes = self.db.get_all_notes(self.search_input.text(), self.user_id)
        for note_id, title in notes:
            item = QListWidgetItem(title or "Untitled")
            item.setData(Qt.ItemDataRole.UserRole, note_id)
            self.notes_list.addItem(item)
            if note_id == self.current_note_id:
                self.notes_list.setCurrentItem(item)

    def create_new_note(self):
        if not self._confirm_discard():
            return
        self._reset_editor()
        self.title_input.setFocus()

    def _normalized_keywords(self):
        return keywords_to_string(keywords_from_string(self.keywords_input.text()))

    def save_note(self):
        title = self.title_input.text().strip()
        content = self.editor.toPlainText()
        keywords = self._normalized_keywords()

        if not title:
            QMessageBox.warning(self, "Missing title", "Please give your note a title before saving.")
            self.title_input.setFocus()
            return False

        try:
            if self.current_note_id is None:
                self.current_note_id = self.db.add_note(title, content, keywords, self.user_id)
                message = "Note created"
            else:
                self.db.update_note(self.current_note_id, title, content, keywords, self.user_id)
                message = "Note updated"

            self.keywords_input.blockSignals(True)
            self.keywords_input.setText(keywords)           # show the cleaned-up list
            self.keywords_input.blockSignals(False)
            self._set_dirty(False)
            self.load_notes_list()
            status_bar = self.statusBar()
            if status_bar is not None:
                status_bar.showMessage(f"{message} successfully", 3000)
            return True
        except Exception as e:
            QMessageBox.critical(self, "Database Error", f"Failed to save note: {e}")
            return False

    def on_note_selected(self, item):
        note_id = item.data(Qt.ItemDataRole.UserRole)
        if note_id == self.current_note_id:
            return
        if not self._confirm_discard():
            self.load_notes_list()  # restore highlight to the open note
            return

        note = self.db.get_note(note_id, self.user_id)
        if note:
            self.current_note_id = note_id
            self.title_input.setText(note[0])
            self.keywords_input.setText(note[2])
            self._references_md = self.citation_manager.reference_list_markdown(note_id)
            self.editor.setPlainText(note[1] or "")
            self.update_live_preview()
            self._set_dirty(False)

    def delete_current_note(self):
        if self.current_note_id is None:
            QMessageBox.warning(self, "No note selected", "Please select a note to delete.")
            return

        confirm = QMessageBox.question(
            self, "Delete note",
            "Are you sure you want to delete this note and its references? This cannot be undone.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )

        if confirm == QMessageBox.StandardButton.Yes:
            self.db.delete_note(self.current_note_id, self.user_id)
            self._reset_editor()
            self.load_notes_list()
            status_bar = self.statusBar()
            if status_bar is not None:
                status_bar.showMessage("Note deleted", 3000)

    def on_content_changed(self):
        self._set_dirty(True)
        self.update_live_preview()

    def _insert_text(self, text):
        """Insert text at the editor cursor and keep the cursor after it."""
        cursor = self.editor.textCursor()
        cursor.insertText(text)
        self.editor.setTextCursor(cursor)
        self.editor.setFocus()

    # --- KEYWORDS ---

    def kw_suggest_keywords(self):
        suggestions = extract_keywords(self.editor.toPlainText(), top_n=8)
        if not suggestions:
            QMessageBox.information(
                self, "No keywords found",
                "Write a little more text in the note first, then try again.")
            return
        merged = keywords_from_string(self.keywords_input.text())
        known = {k.lower() for k in merged}
        added = [k for k in suggestions if k.lower() not in known]
        self.keywords_input.setText(keywords_to_string(merged + added))
        status_bar = self.statusBar()
        if status_bar is not None:
            status_bar.showMessage(
                f"{len(added)} keyword{'s' if len(added) != 1 else ''} added - edit the list if you like, "
                "then save the note", 5000)

    # --- IMAGES ---

    def _insert_images(self, paths):
        inserted = []
        for path in paths:
            try:
                rel_path = import_image(path, self.app_dir)
            except (ValueError, OSError) as e:
                QMessageBox.warning(self, "Cannot insert image", f"{os.path.basename(path)}: {e}")
                continue
            inserted.append(markdown_for_image(rel_path))
        if inserted:
            cursor = self.editor.textCursor()
            prefix = "\n\n" if cursor.positionInBlock() > 0 else ""
            self._insert_text(prefix + "\n\n".join(inserted) + "\n\n")
            status_bar = self.statusBar()
            if status_bar is not None:
                status_bar.showMessage(f"{len(inserted)} image(s) inserted", 3000)

    def img_insert_image(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Insert image", "", IMAGE_FILTER)
        if paths:
            self._insert_images(paths)

    def img_on_files_dropped(self, paths):
        self._insert_images(paths)

    def img_on_image_pasted(self, image):
        """Screenshot / copied picture from the clipboard."""
        temp_path = os.path.join(tempfile.gettempdir(), f"pasted_{int(time.time())}.png")
        try:
            if image.isNull() or not image.save(temp_path, "PNG"):
                raise OSError("clipboard image could not be read")
            self._insert_images([temp_path])
        except OSError as e:
            QMessageBox.warning(self, "Cannot paste image", str(e))
        finally:
            if os.path.exists(temp_path):
                os.remove(temp_path)

    # --- CITATIONS ---

    def cit_refresh_references(self):
        self._references_md = (
            self.citation_manager.reference_list_markdown(self.current_note_id)
            if self.current_note_id is not None else "")
        self.update_live_preview()

    def cit_open_dialog(self):
        if self.current_note_id is None:
            if not self.title_input.text().strip():
                QMessageBox.information(
                    self, "Save the note first",
                    "References belong to a note. Give the note a title and save it, then open Citations.")
                self.title_input.setFocus()
                return
            if not self.save_note():
                return
        dialog = CitationDialog(self.citation_manager, self.current_note_id,
                                self.title_input.text().strip(), self)
        dialog.citations_changed.connect(self.cit_refresh_references)
        dialog.insert_requested.connect(self._insert_text)
        dialog.exec()
        self.cit_refresh_references()

    # --- EXPORT ---

    def _export(self, kind):
        title = self.title_input.text().strip() or "Untitled"
        text = self.editor.toPlainText()
        if not text.strip():
            QMessageBox.information(self, "Nothing to export", "The note is empty.")
            return
        suggested = re.sub(r'[\\/:*?"<>|]+', "_", title).strip() or "note"
        if kind == "pdf":
            path, _ = QFileDialog.getSaveFileName(
                self, "Export as PDF", f"{suggested}.pdf", "PDF files (*.pdf)")
        else:
            path, _ = QFileDialog.getSaveFileName(
                self, "Export as Word document", f"{suggested}.docx", "Word documents (*.docx)")
        if not path:
            return
        extension = ".pdf" if kind == "pdf" else ".docx"
        if not path.lower().endswith(extension):
            path += extension

        keywords = keywords_from_string(self.keywords_input.text())
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            export = exporter.export_pdf if kind == "pdf" else exporter.export_docx
            export(title, text, path, self.app_dir, keywords=keywords,
                   references_md=self._references_md)
        except Exception as e:
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "Export failed", f"Could not export the note:\n{e}")
            return
        QApplication.restoreOverrideCursor()
        status_bar = self.statusBar()
        if status_bar is not None:
            status_bar.showMessage(f"Exported to {path}", 6000)
        QMessageBox.information(self, "Export complete", f"Saved:\n{path}")

    def exp_export_pdf(self):
        self._export("pdf")

    def exp_export_docx(self):
        self._export("docx")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(APP_QSS)

    db = DatabaseManager(os.path.join(get_data_directory(), "research_notes.db"))
    auth = AuthManager(db)
    while True:                                   # login -> work -> log out -> login ...
        dialog = LoginDialog(auth)
        if not dialog.exec():
            break
        user = dialog.user
        if user is None:
            continue
        if auth.user_count() == 1:                # first account adopts the old notes
            db.claim_unowned_notes(user["id"])
        window = ResearchApp(user)
        window.show()
        app.exec()
        if not window.logged_out:
            break
    sys.exit(0)


if __name__ == "__main__":
    main()
