"""End-to-end checks of the whole window (offscreen), using a temporary data folder."""
import os
import tempfile
import unittest
from unittest import mock

from PyQt6.QtGui import QColor, QImage
from PyQt6.QtWidgets import QApplication, QMessageBox

import app as app_module
from docx import Document

_qapp = QApplication.instance() or QApplication(["test"])

JOURNAL = {"source_type": "journal", "authors": ["Smith, J. A."], "year": "2023", "title": "A paper",
           "container": "Journal of AI", "volume": "1", "issue": "2", "pages": "3-4"}


class AppFlowTests(unittest.TestCase):
    def setUp(self):
        self.cwd = os.getcwd()
        self.tmp = tempfile.TemporaryDirectory()
        patcher = mock.patch.object(app_module, "get_data_directory", return_value=self.tmp.name)
        patcher.start()
        self.addCleanup(patcher.stop)
        for name in ("information", "warning", "critical"):
            p = mock.patch.object(QMessageBox, name, return_value=QMessageBox.StandardButton.Ok)
            p.start()
            self.addCleanup(p.stop)
        self.w = app_module.ResearchApp()

    def tearDown(self):
        self.w._dirty = False
        self.w.close()
        self.w.deleteLater()
        os.chdir(self.cwd)
        self.tmp.cleanup()

    def test_logged_in_window_shows_only_own_notes(self):
        from auth import AuthManager
        auth = AuthManager(self.w.db)
        alice = auth.register("alice_t", "secret1", "secret1", "Alice")
        bob = auth.register("bob_t", "secret2", "secret2", "Bob")
        self.w.db.add_note("Alice private", "x", "", alice["id"])
        self.w.db.add_note("Bob private", "x", "", bob["id"])
        window = app_module.ResearchApp(alice)
        titles = [window.notes_list.item(i).text() for i in range(window.notes_list.count())]
        self.assertIn("Alice private", titles)
        self.assertNotIn("Bob private", titles)
        self.assertIn("Alice", window.windowTitle())
        window.log_out()
        self.assertTrue(window.logged_out)

    def test_preview_scrolls_to_cursor_line(self):
        from PyQt6.QtCore import QEventLoop, QTimer
        from PyQt6.QtGui import QTextCursor
        self.w.resize(1200, 700)
        self.w.show()
        loop = QEventLoop()
        QTimer.singleShot(1500, loop.quit)
        loop.exec()
        text = "\n\n".join(f"# Part {i}\n\n" + "para line " * 30 for i in range(30))
        self.w.editor.setPlainText(text)
        loop = QEventLoop()
        QTimer.singleShot(800, loop.quit)
        loop.exec()
        cursor = self.w.editor.textCursor()
        cursor.movePosition(QTextCursor.MoveOperation.End)
        self.w.editor.setTextCursor(cursor)
        result = []
        loop = QEventLoop()
        QTimer.singleShot(1800, lambda: self.w.preview_view.page().runJavaScript(
            "window.scrollY", lambda v: (result.append(v), loop.quit())))
        loop.exec()
        self.assertTrue(result and result[0] > 500, result)

    def _png(self, name="shot.png"):
        path = os.path.join(self.tmp.name, name)
        image = QImage(300, 200, QImage.Format.Format_RGB32)
        image.fill(QColor("#10b981"))
        image.save(path)
        return path

    def _new_note(self, title="Deep learning", text=None):
        self.w.title_input.setText(title)
        self.w.editor.setPlainText(
            text or "# Deep learning\n\nDeep learning models learn representations. "
                    "Deep learning needs data; dataset bias hurts results.\n")

    def test_save_reopen_with_keywords(self):
        self._new_note()
        self.w.kw_suggest_keywords()
        self.assertIn("deep learning", self.w.keywords_input.text())
        self.assertTrue(self.w.save_note())
        nid = self.w.current_note_id
        self.w.create_new_note()
        self.assertEqual(self.w.keywords_input.text(), "")
        self.w.on_note_selected(self.w.notes_list.item(0))
        self.assertEqual(self.w.current_note_id, nid)
        self.assertIn("deep learning", self.w.keywords_input.text())

    def test_save_requires_title(self):
        self.w.editor.setPlainText("text")
        self.assertFalse(self.w.save_note())
        self.assertIsNone(self.w.current_note_id)

    def test_search_by_keyword(self):
        self._new_note()
        self.w.keywords_input.setText("zebra")
        self.w.save_note()
        self.w.search_input.setText("zebra")
        self.assertEqual(self.w.notes_list.count(), 1)
        self.w.search_input.setText("nothing-matches")
        self.assertEqual(self.w.notes_list.count(), 0)

    def test_insert_image_copies_file_and_adds_markdown(self):
        self._new_note()
        self.w._insert_images([self._png()])
        self.assertIn("![shot](images/shot.png)", self.w.editor.toPlainText())
        self.assertTrue(os.path.isfile(os.path.join(self.tmp.name, "images", "shot.png")))

    def test_pasted_image(self):
        self._new_note()
        image = QImage(50, 50, QImage.Format.Format_RGB32)
        image.fill(QColor("red"))
        self.w.img_on_image_pasted(image)
        self.assertRegex(self.w.editor.toPlainText(), r"!\[pasted \d+\]\(images/pasted_\d+\.png\)")

    def test_unsupported_image_is_refused(self):
        bad = os.path.join(self.tmp.name, "x.txt")
        open(bad, "w").close()
        before = self.w.editor.toPlainText()
        self.w._insert_images([bad])
        self.assertEqual(self.w.editor.toPlainText(), before)

    def test_citations_show_in_references_and_cascade_on_delete(self):
        self._new_note()
        self.w.save_note()
        nid = self.w.current_note_id
        self.w.citation_manager.add(nid, JOURNAL)
        self.w.cit_refresh_references()
        self.assertIn("## References", self.w._references_md)
        self.w.on_note_selected(self.w.notes_list.item(0)) if self.w.current_note_id != nid else None
        with mock.patch.object(QMessageBox, "question", return_value=QMessageBox.StandardButton.Yes):
            self.w.delete_current_note()
        self.assertEqual(self.w.citation_manager.list_for_note(nid), [])
        self.assertEqual(self.w._references_md, "")

    def test_citation_dialog_requires_saved_note(self):
        with mock.patch.object(app_module, "CitationDialog") as dialog:
            self.w.cit_open_dialog()
            dialog.assert_not_called()

    def test_export_docx_and_pdf(self):
        self._new_note(text="# Heading\n\n![fig](images/shot.png)\n\nBody text")
        self.w._insert_images([self._png()])
        self.w.keywords_input.setText("alpha, beta")
        self.w.save_note()
        self.w.citation_manager.add(self.w.current_note_id, JOURNAL)
        self.w.cit_refresh_references()

        docx_path = os.path.join(self.tmp.name, "out.docx")
        pdf_path = os.path.join(self.tmp.name, "out.pdf")
        with mock.patch.object(app_module.QFileDialog, "getSaveFileName", return_value=(docx_path, "")):
            self.w.exp_export_docx()
        texts = [p.text for p in Document(docx_path).paragraphs]
        self.assertIn("Keywords: alpha, beta", texts)
        self.assertTrue(any("Smith, J. A. (2023)" in t for t in texts))

        with mock.patch.object(app_module.QFileDialog, "getSaveFileName", return_value=(pdf_path, "")):
            self.w.exp_export_pdf()
        with open(pdf_path, "rb") as f:
            self.assertEqual(f.read(5), b"%PDF-")

    def test_export_empty_note_is_refused(self):
        with mock.patch.object(app_module.QFileDialog, "getSaveFileName") as chooser:
            self.w.exp_export_pdf()
            chooser.assert_not_called()

    def test_dirty_flag(self):
        self.assertFalse(self.w._dirty)
        self.w.editor.setPlainText("x")
        self.assertTrue(self.w._dirty)
        self.w.title_input.setText("t")
        self.w.save_note()
        self.assertFalse(self.w._dirty)


if __name__ == "__main__":
    unittest.main()
