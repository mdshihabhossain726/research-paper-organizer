import os
import tempfile
import unittest

from docx import Document

import exporter

NOTE = """# Introduction

Some **bold** and *italic* text.

- item one
- item two

| A | B |
|---|---|
| 1 | 2 |

![My figure](images/pic.png)

```
print("hi")
```

[flow]Collect<br>Analyze[/flow]

[math]E = mc/2[/math]
"""
REFS = "## References\n\nSmith, J. (2023). Title. *Journal*, *1*(2), 3–4.\n"


def make_png(path):
    from PyQt6.QtGui import QImage, QColor
    image = QImage(400, 250, QImage.Format.Format_RGB32)
    image.fill(QColor("#6366f1"))
    image.save(path)


class DocxTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = self.tmp.name
        os.makedirs(os.path.join(self.base, "images"))
        make_png(os.path.join(self.base, "images", "pic.png"))
        self.out = os.path.join(self.base, "out.docx")

    def tearDown(self):
        self.tmp.cleanup()

    def _export(self, text=NOTE, **kw):
        exporter.export_docx("My Note", text, self.out, self.base, **kw)
        return Document(self.out)

    def test_structure(self):
        doc = self._export(keywords=["bias", "data"], references_md=REFS)
        styles = {p.style.name for p in doc.paragraphs}
        texts = [p.text for p in doc.paragraphs]
        self.assertEqual(doc.paragraphs[0].text, "My Note")
        self.assertIn("Title", styles)
        self.assertIn("Heading 1", styles)
        self.assertIn("List Bullet", styles)
        self.assertIn("Keywords: bias, data", texts)
        self.assertIn("References", texts)
        self.assertTrue(any("Smith, J. (2023)" in t for t in texts))

    def test_image_caption_table_and_shortcodes(self):
        doc = self._export()
        texts = [p.text for p in doc.paragraphs]
        self.assertEqual(len(doc.inline_shapes), 1)
        self.assertIn("Figure 1: My figure", texts)
        self.assertEqual(len(doc.tables), 1)
        self.assertEqual(doc.tables[0].cell(1, 1).text, "2")
        self.assertTrue(any("Collect" in t and "Analyze" in t for t in texts))
        self.assertTrue(any("mc / 2" in t for t in texts))

    def test_inline_formatting(self):
        doc = self._export("plain **bold** *it*")
        runs = {r.text: (r.bold, r.italic) for r in doc.paragraphs[-1].runs}
        self.assertTrue(runs["bold"][0])
        self.assertTrue(runs["it"][1])

    def test_missing_image_does_not_crash(self):
        doc = self._export("![x](images/missing.png)")
        self.assertTrue(any("Image not available" in p.text for p in doc.paragraphs))

    def test_empty_note(self):
        doc = self._export("")
        self.assertEqual(doc.paragraphs[0].text, "My Note")

    def test_odd_characters(self):
        doc = self._export("control \x01 char and unicode: বাংলা é")
        self.assertTrue(any("বাংলা" in p.text for p in doc.paragraphs))


class PdfTests(unittest.TestCase):
    def test_pdf_is_created(self):
        from PyQt6.QtWidgets import QApplication
        app = QApplication.instance() or QApplication(["test"])
        self.assertIsNotNone(app)
        with tempfile.TemporaryDirectory() as base:
            os.makedirs(os.path.join(base, "images"))
            make_png(os.path.join(base, "images", "pic.png"))
            out = os.path.join(base, "out.pdf")
            exporter.export_pdf("My Note", NOTE, out, base, keywords=["a"], references_md=REFS)
            with open(out, "rb") as f:
                head = f.read(5)
            self.assertEqual(head, b"%PDF-")
            self.assertGreater(os.path.getsize(out), 5000)

    def test_export_html_has_captions_keywords_references(self):
        html = exporter.build_export_html("T <x>", "![cap](images/a.png)", ["k1", "k2"], REFS)
        self.assertIn("Figure 1: cap", html)
        self.assertIn("k1, k2", html)
        self.assertIn("References", html)
        self.assertIn("T &lt;x&gt;", html)


if __name__ == "__main__":
    unittest.main()


class DocxNewShortcodeTests(unittest.TestCase):
    def test_boxes_diagrams_pagebreak(self):
        import tempfile
        from docx import Document
        from PyQt6.QtGui import QGuiApplication
        self._app = QGuiApplication.instance() or QGuiApplication(["t"])  # keep a reference alive
        md = ('[note]Careful[/note]\n\n[graph type=bar title="Sales"]\nA: 1\nB: 2\n[/graph]\n\n'
              '[pagebreak]\n\n[highlight]hl[/highlight] x[sup]2[/sup]\n\n[toc]\n\n# Head\n\n'
              '[compare]\nA\n- x\n|||\nB\n- y\n[/compare]\n')
        with tempfile.TemporaryDirectory() as d:
            out = d + "/o.docx"
            exporter.export_docx("T", md, out, d)
            doc = Document(out)
        texts = [p.text for p in doc.paragraphs]
        self.assertTrue(any("Careful" in t for t in texts))
        self.assertIn("Figure 1: Sales", texts)
        self.assertEqual(len(doc.inline_shapes), 1)
        self.assertEqual(len(doc.tables), 1)
        self.assertIn('w:br w:type="page"', doc.element.xml)
