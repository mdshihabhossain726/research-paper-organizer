import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtCore import Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication

from editor_assist import MarkdownEditor

_app = QApplication.instance() or QApplication(["test"])


def make(text=""):
    ed = MarkdownEditor()
    ed.show()
    ed.setPlainText(text)
    c = ed.textCursor()
    c.movePosition(c.MoveOperation.End)
    ed.setTextCursor(c)
    return ed


class EditorAssistTests(unittest.TestCase):
    def test_snippet_cursor_position(self):
        ed = make()
        ed.insert_snippet("bold")
        self.assertEqual(ed.toPlainText(), "****")
        self.assertEqual(ed.textCursor().position(), 2)

    def test_wrap_selection(self):
        ed = make("hello")
        ed.selectAll()
        ed.insert_snippet("bold")
        self.assertEqual(ed.toPlainText(), "**hello**")

    def test_heading(self):
        ed = make()
        ed.insert_snippet("h2")
        self.assertEqual(ed.toPlainText(), "## ")

    def test_slash_popup_filters(self):
        ed = make()
        QTest.keyClicks(ed, "/ta")
        self.assertEqual(ed._completer.completionPrefix(), "/ta")
        self.assertEqual(ed._completer.completionCount(), 1)

    def test_no_popup_mid_word(self):
        ed = make()
        QTest.keyClicks(ed, "a/b")
        self.assertFalse(ed._completer.popup().isVisible())

    def test_accept_completion_replaces_trigger(self):
        ed = make()
        QTest.keyClicks(ed, "/h1")
        ed._on_completion("/h1   Heading 1")
        self.assertEqual(ed.toPlainText(), "# ")

    def test_table_keeps_pipes_and_cursor_in_first_cell(self):
        ed = make()
        ed.insert_snippet("table")
        self.assertTrue(ed.toPlainText().startswith("| Column 1 | Column 2 |"))
        self.assertEqual(ed.toPlainText().count("|"), 9)
        ed.insertPlainText("x")
        self.assertIn("| x | |", ed.toPlainText())

    def test_flow_snippet(self):
        ed = make()
        QTest.keyClicks(ed, "/flow")
        ed._on_completion("/flow   Flow diagram")
        self.assertTrue(ed.toPlainText().startswith("[flow]"))
        self.assertIn("[/flow]", ed.toPlainText())

    def test_bullet_list_continues(self):
        ed = make("- one")
        QTest.keyClick(ed, Qt.Key.Key_Return)
        self.assertEqual(ed.toPlainText(), "- one\n- ")

    def test_numbered_list_increments(self):
        ed = make("1. one")
        QTest.keyClick(ed, Qt.Key.Key_Return)
        self.assertEqual(ed.toPlainText(), "1. one\n2. ")

    def test_empty_item_ends_list(self):
        ed = make("- one\n- ")
        QTest.keyClick(ed, Qt.Key.Key_Return)
        self.assertEqual(ed.toPlainText(), "- one\n")

    def test_dropped_image_file_emits_signal(self):
        from PyQt6.QtCore import QMimeData, QUrl
        got = []
        ed = make()
        ed.image_files_dropped.connect(got.append)
        mime = QMimeData()
        mime.setUrls([QUrl.fromLocalFile("/tmp/a.png"), QUrl.fromLocalFile("/tmp/b.txt")])
        ed.insertFromMimeData(mime)
        self.assertEqual(got, [["/tmp/a.png"]])
        self.assertEqual(ed.toPlainText(), "")

    def test_pasted_image_emits_signal(self):
        from PyQt6.QtCore import QMimeData
        from PyQt6.QtGui import QImage
        got = []
        ed = make()
        ed.image_pasted.connect(got.append)
        mime = QMimeData()
        mime.setImageData(QImage(10, 10, QImage.Format.Format_RGB32))
        ed.insertFromMimeData(mime)
        self.assertEqual(len(got), 1)

    def test_plain_text_paste_still_works(self):
        from PyQt6.QtCore import QMimeData
        ed = make()
        mime = QMimeData()
        mime.setText("hello")
        ed.insertFromMimeData(mime)
        self.assertEqual(ed.toPlainText(), "hello")

    def test_plain_enter_unchanged(self):
        ed = make("hello")
        QTest.keyClick(ed, Qt.Key.Key_Return)
        self.assertEqual(ed.toPlainText(), "hello\n")


if __name__ == "__main__":
    unittest.main()
