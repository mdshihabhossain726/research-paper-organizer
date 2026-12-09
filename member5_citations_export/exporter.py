"""Export a note to PDF and DOCX.

The exporters take plain data (title, Markdown text, keywords, references), not
widgets, so the DOCX part is testable without a GUI.

* PDF  : the note is rendered to HTML with the same engine as the live preview
         and printed by Qt WebEngine (so it looks like the preview, incl. [flow]/[math]).
* DOCX : the Markdown is converted to HTML and written with python-docx
         (headings, lists, bold/italic/code, tables, images, graphs and shapes with captions,
          callout boxes, highlight, super/subscript, page breaks).
"""
import html as html_lib
import io
import os
import re
from html.parser import HTMLParser

import shortcodes
from images import resolve_image_path
from preview import render_markdown_html, PREVIEW_CSS

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f]")


def _clean(text):
    return _CONTROL_CHARS.sub("", text or "")


def compose_markdown(markdown_text, references_md=""):
    """Note text followed by its reference list (if any)."""
    text = markdown_text or ""
    if references_md and references_md.strip():
        text = text.rstrip() + "\n\n" + references_md.strip() + "\n"
    return text


# ============================================================== PDF (HTML)
def add_figure_captions(html):
    """Put 'Figure N: alt text' under every image (same as the live preview)."""
    counter = {"n": 0}

    def repl(match):
        counter["n"] += 1
        tag = match.group(0)
        alt = re.search(r'alt="([^"]*)"', tag)
        alt_text = alt.group(1) if alt else "Figure"
        return f'{tag}<figcaption>Figure {counter["n"]}: {alt_text}</figcaption>'

    return re.sub(r"<img\b[^>]*>", repl, html)


def build_export_html(title, markdown_text, keywords=None, references_md=""):
    """Complete HTML document used for the PDF."""
    body = add_figure_captions(render_markdown_html(compose_markdown(markdown_text, references_md)))
    keyword_line = ""
    if keywords:
        keyword_line = f'<p class="keywords"><b>Keywords:</b> {html_lib.escape(", ".join(keywords))}</p>'
    print_css = """
    body { background: #ffffff; padding: 0; margin: 0; }
    p:has(img) { background: none; border: none; padding: 0; }
    img { max-width: 90%; max-height: 420px; box-shadow: none; }
    .doc-title { font-size: 28px; margin: 0 0 6px 0; }
    .keywords { color: #4b5563; font-style: italic; margin-bottom: 22px; }
    pre, tr, img, figcaption, .sc-box, .sc-diagram { page-break-inside: avoid; }
    .sc-pagebreak { border: none; margin: 0; }
    .sc-pagebreak span { display: none; }
    .sc-diagram svg { border: none; }
    """
    return (
        '<!DOCTYPE html><html><head><meta charset="utf-8">'
        f"<title>{html_lib.escape(title)}</title><style>{PREVIEW_CSS}{print_css}</style></head><body>"
        f'<h1 class="doc-title">{html_lib.escape(title)}</h1>{keyword_line}{body}</body></html>'
    )


def export_pdf(title, markdown_text, out_path, base_dir, keywords=None, references_md="",
               timeout_ms=60000):
    """Write a PDF. Needs a running QApplication (uses Qt WebEngine)."""
    from PyQt6.QtCore import QEventLoop, QMarginsF, QTimer, QUrl
    from PyQt6.QtGui import QPageLayout, QPageSize
    from PyQt6.QtWebEngineCore import QWebEnginePage

    html = build_export_html(title, markdown_text, keywords, references_md)
    page = QWebEnginePage()
    loop = QEventLoop()
    state = {"ok": False, "done": False}

    def finish(ok):
        state["ok"], state["done"] = ok, True
        loop.quit()

    def on_loaded(ok):
        if not ok:
            finish(False)
            return
        layout = QPageLayout(QPageSize(QPageSize.PageSizeId.A4), QPageLayout.Orientation.Portrait,
                             QMarginsF(18, 18, 18, 18), QPageLayout.Unit.Millimeter)
        page.printToPdf(out_path, layout)

    page.loadFinished.connect(on_loaded)
    page.pdfPrintingFinished.connect(lambda _path, ok: finish(bool(ok)))
    QTimer.singleShot(timeout_ms, loop.quit)
    page.setHtml(html, QUrl.fromLocalFile(os.path.abspath(base_dir) + os.sep))
    loop.exec()
    page.deleteLater()
    if not state["ok"]:
        raise RuntimeError("PDF export failed or timed out.")


# ================================================================== DOCX
def svg_to_png(svg, scale=2.0):
    """Draw an SVG picture to PNG bytes with Qt (None if Qt / a running app is not available)."""
    try:
        from PyQt6.QtCore import QBuffer, QByteArray, QIODevice
        from PyQt6.QtGui import QColor, QGuiApplication, QImage, QPainter
        from PyQt6.QtSvg import QSvgRenderer
    except ImportError:
        return None
    if QGuiApplication.instance() is None:
        return None
    renderer = QSvgRenderer(QByteArray(svg.encode("utf-8")))
    if not renderer.isValid():
        return None
    size = renderer.defaultSize()
    image = QImage(int(size.width() * scale), int(size.height() * scale), QImage.Format.Format_ARGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
    renderer.render(painter)
    painter.end()
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "PNG")
    return bytes(buffer.data())


_BOX_FILL = {"sc-note": "EEF2FF", "sc-tip": "ECFDF5", "sc-warning": "FFFBEB",
             "sc-definition": "F5F3FF", "sc-abstract": "F8FAFC"}
_BOX_EDGE = {"sc-note": "6366F1", "sc-tip": "10B981", "sc-warning": "F59E0B",
             "sc-definition": "8B5CF6", "sc-abstract": "64748B"}
# children that may follow w:pBdr / w:shd inside w:pPr (keeps the XML in Word's schema order)
_PPR_AFTER_SHD = ("w:tabs", "w:suppressAutoHyphens", "w:kinsoku", "w:wordWrap", "w:overflowPunct",
                  "w:topLinePunct", "w:autoSpaceDE", "w:autoSpaceDN", "w:bidi", "w:adjustRightInd",
                  "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:mirrorIndents",
                  "w:suppressOverlap", "w:jc", "w:textDirection", "w:textAlignment",
                  "w:textboxTightWrap", "w:outlineLvl", "w:divId", "w:cnfStyle", "w:rPr", "w:sectPr",
                  "w:pPrChange")


def _style_box(paragraph, kind):
    """Shaded paragraph with a coloured left bar (callout boxes)."""
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Inches
    properties = paragraph._p.get_or_add_pPr()
    border = OxmlElement("w:pBdr")
    left = OxmlElement("w:left")
    for key, value in (("val", "single"), ("sz", "24"), ("space", "6"), ("color", _BOX_EDGE[kind])):
        left.set(qn(f"w:{key}"), value)
    border.append(left)
    properties.insert_element_before(border, "w:shd", *_PPR_AFTER_SHD)
    shade = OxmlElement("w:shd")
    for key, value in (("val", "clear"), ("color", "auto"), ("fill", _BOX_FILL[kind])):
        shade.set(qn(f"w:{key}"), value)
    properties.insert_element_before(shade, *_PPR_AFTER_SHD)
    paragraph.paragraph_format.left_indent = Inches(0.15)
    paragraph.paragraph_format.right_indent = Inches(0.1)


class _DocxBuilder(HTMLParser):
    """Walks the HTML made by shortcodes.render(..., 'docx') and writes it with python-docx."""

    def __init__(self, document, base_dir, diagrams=()):
        super().__init__(convert_charrefs=True)
        self.doc = document
        self.base_dir = base_dir
        self.diagrams = list(diagrams)
        self.para = None
        self.bold = self.italic = self.code = self.mark = self.sup = self.sub = 0
        self.in_pre = False
        self.lists = []                 # stack of ["ul"|"ol", counter]
        self.in_li = False
        self.in_quote = 0
        self.heading = None
        self.table = None               # list of rows; row = list of [text, is_header]
        self.cell = None
        self.figure_no = 0
        self.div_stack = []
        self.box = None
        self.error = 0

    # -- paragraph helpers
    def _new_para(self, style=None):
        self.para = self.doc.add_paragraph(style=style)
        if self.box:
            _style_box(self.para, self.box)
        return self.para

    def _ensure_para(self):
        if self.para is None:
            self._new_para("Quote" if self.in_quote and not self.box else None)
        return self.para

    def _rstrip_para(self):
        """Remove the trailing space left by whitespace between block tags."""
        if self.para is not None and self.para.runs and not self.in_pre:
            last = self.para.runs[-1]
            if last.text and not last._r.xpath("./w:br") and not last._r.xpath("./w:drawing"):
                last.text = last.text.rstrip()

    def _add_text(self, text):
        if not text:
            return
        if self.para is not None and not self.para.text:
            text = text.lstrip()
            if not text:
                return
        run = self._ensure_para().add_run(text)
        run.bold = bool(self.bold) or None
        run.italic = bool(self.italic) or None
        if self.code:
            from docx.shared import Pt
            run.font.name = "Consolas"
            run.font.size = Pt(10)
        if self.mark:
            from docx.enum.text import WD_COLOR_INDEX
            run.font.highlight_color = WD_COLOR_INDEX.YELLOW
        if self.sup:
            run.font.superscript = True
        if self.sub:
            run.font.subscript = True
        if self.error:
            from docx.shared import RGBColor
            run.font.color.rgb = RGBColor(0xB9, 0x1C, 0x1C)

    # -- pictures
    def _caption(self, text):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        self.figure_no += 1
        caption = self.doc.add_paragraph(style="Caption")
        caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
        caption.add_run(f"Figure {self.figure_no}: {text or 'Figure'}")
        self.para = None

    def _add_image(self, attrs):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Inches
        src, alt = attrs.get("src", ""), attrs.get("alt", "")
        self.para = None
        path = None if re.match(r"^[a-z]+://", src) else resolve_image_path(src, self.base_dir)
        paragraph = self._new_para()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        try:
            if not path or not os.path.isfile(path):
                raise FileNotFoundError(src)
            shape = paragraph.add_run().add_picture(path)
            max_w, max_h = Inches(6.0), Inches(6.5)
            scale = min(1.0, max_w / shape.width, max_h / shape.height)
            if scale < 1.0:
                shape.width, shape.height = int(shape.width * scale), int(shape.height * scale)
        except Exception:
            paragraph.add_run(f"[Image not available: {src}]").italic = True
        self._caption(alt)

    def _add_diagram(self, index):
        from docx.enum.text import WD_ALIGN_PARAGRAPH
        from docx.shared import Inches
        diagram = self.diagrams[index]
        self.para = None
        paragraph = self._new_para()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        png = svg_to_png(diagram.svg)
        if png:
            paragraph.add_run().add_picture(io.BytesIO(png), width=Inches(min(6.0, diagram.width / 95)))
        else:
            paragraph.add_run(f"[Diagram not available: {diagram.caption}]").italic = True
        self._caption(diagram.caption)

    # -- tables
    def _finish_table(self):
        rows = self.table
        self.table = None
        if not rows:
            return
        cols = max(len(r) for r in rows)
        table = self.doc.add_table(rows=len(rows), cols=cols)
        table.style = "Table Grid"
        for r, row in enumerate(rows):
            for c, (text, is_header) in enumerate(row):
                lines = [ln.strip() for ln in text.split("\n") if ln.strip("\x01\x02 ")]
                cell = table.cell(r, c)
                for n, line in enumerate(lines or [""]):
                    paragraph = cell.paragraphs[0] if n == 0 else cell.add_paragraph()
                    heading = "\x01" in line
                    run = paragraph.add_run(line.replace("\x01", "").replace("\x02", "").strip())
                    run.bold = True if (is_header or heading) else None
        self.doc.add_paragraph()

    def _cell_tag(self, tag):
        text = self.cell[0]
        if tag == "li":
            self.cell[0] += "\n• "
        elif tag in ("p", "br"):
            self.cell[0] += "" if text.endswith("\n") or not text else "\n"
        elif re.fullmatch(r"h[1-6]", tag):
            self.cell[0] += "\n\x01"

    # -- HTMLParser callbacks
    def _start_div(self, attrs):
        classes = (attrs.get("class") or "").split()
        self.div_stack.append(classes)
        if "sc-diagram" in classes:
            self._add_diagram(int(attrs.get("data-n", "0")))
        elif "sc-pagebreak" in classes:
            self.para = None
            self.doc.add_page_break()
        elif "sc-box" in classes:
            kind = next((c for c in classes if c in _BOX_FILL), "sc-note")
            self.para = None
            self.box = kind
        elif "sc-title" in classes:
            self.para = None
            self.bold += 1
            self._ensure_para()
        elif "sc-error" in classes:
            self.para = None
            self.error += 1
            self._ensure_para()

    def _end_div(self):
        classes = self.div_stack.pop() if self.div_stack else []
        if "sc-title" in classes:
            self.bold = max(0, self.bold - 1)
            self.para = None
        elif "sc-box" in classes:
            self.box = None
            self.para = None
        elif "sc-error" in classes:
            self.error = max(0, self.error - 1)
            self.para = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "table":
            self.table = []
            return
        if tag == "tr" and self.table is not None:
            self.table.append([])
            return
        if tag in ("td", "th") and self.table is not None:
            self.cell = ["", tag == "th"]
            self.table[-1].append(self.cell)
            return
        if self.cell is not None:
            self._cell_tag(tag)
            return

        if tag == "div":
            self._start_div(attrs)
        elif re.fullmatch(r"h[1-6]", tag):
            self.heading = int(tag[1])
            self.para = self.doc.add_heading("", level=min(self.heading, 4))
        elif tag == "p":
            if not (self.in_li and self.para is not None):
                self.para = None
                self._ensure_para()
        elif tag in ("strong", "b"):
            self.bold += 1
        elif tag in ("em", "i"):
            self.italic += 1
        elif tag == "code":
            self.code += 1
        elif tag == "mark":
            self.mark += 1
        elif tag == "sup":
            self.sup += 1
        elif tag == "sub":
            self.sub += 1
        elif tag == "pre":
            self.in_pre = True
            self.para = None
        elif tag in ("ul", "ol"):
            self.lists.append([tag, 0])
            self.para = None
        elif tag == "li":
            self.in_li = True
            kind, _count = self.lists[-1] if self.lists else ("ul", 0)
            depth = max(len(self.lists), 1)
            if kind == "ol":
                from docx.shared import Inches
                self.lists[-1][1] += 1
                self._new_para()
                self.para.paragraph_format.left_indent = Inches(0.3 * depth)
                self.para.paragraph_format.first_line_indent = Inches(-0.25)
                self.para.add_run(f"{self.lists[-1][1]}. ")
            else:
                style = "List Bullet" if depth == 1 else f"List Bullet {min(depth, 3)}"
                self._new_para(style)
        elif tag == "br":
            if self.para is not None:
                self.para.add_run().add_break()
        elif tag == "blockquote":
            self.in_quote += 1
            self.para = None
        elif tag == "img":
            self._add_image(attrs)
        elif tag == "hr":
            self.para = None
            self._new_para().add_run("─" * 30)
            self.para = None

    def handle_endtag(self, tag):
        if tag == "td" or tag == "th":
            self.cell = None
            return
        if tag == "table":
            self._finish_table()
            return
        if self.cell is not None:
            if re.fullmatch(r"h[1-6]", tag):
                self.cell[0] += "\x02\n"
            elif tag in ("p", "li"):
                self.cell[0] += "\n"
            return
        if tag in ("p", "li", "blockquote") or re.fullmatch(r"h[1-6]", tag):
            self._rstrip_para()
        if tag == "div":
            self._end_div()
        elif re.fullmatch(r"h[1-6]", tag):
            self.heading = None
            self.para = None
        elif tag == "p":
            if not self.in_li:
                self.para = None
        elif tag in ("strong", "b"):
            self.bold = max(0, self.bold - 1)
        elif tag in ("em", "i"):
            self.italic = max(0, self.italic - 1)
        elif tag == "code":
            self.code = max(0, self.code - 1)
        elif tag == "mark":
            self.mark = max(0, self.mark - 1)
        elif tag == "sup":
            self.sup = max(0, self.sup - 1)
        elif tag == "sub":
            self.sub = max(0, self.sub - 1)
        elif tag == "pre":
            self.in_pre = False
            self.para = None
        elif tag in ("ul", "ol"):
            if self.lists:
                self.lists.pop()
            self.para = None
        elif tag == "li":
            self.para = None
            self.in_li = False
        elif tag == "blockquote":
            self.in_quote = max(0, self.in_quote - 1)
            self.para = None

    def handle_data(self, data):
        data = _clean(data)
        if self.cell is not None:
            self.cell[0] += re.sub(r"[ \t\r\n]+", " ", data)
            return
        if self.table is not None:
            return
        if self.in_pre:
            if self.para is None:
                self._new_para()
            lines = data.split("\n")
            from docx.shared import Pt
            for i, line in enumerate(lines):
                if i:
                    self.para.add_run().add_break()
                if line:
                    run = self.para.add_run(line)
                    run.font.name = "Consolas"
                    run.font.size = Pt(9.5)
            return
        text = re.sub(r"\s+", " ", data)
        if self.para is None:
            text = text.lstrip()
        if not text.strip() and self.para is None:
            return
        if self.heading is not None:
            self.para.add_run(text)
        else:
            self._add_text(text)


def export_docx(title, markdown_text, out_path, base_dir, keywords=None, references_md=""):
    """Write a Word document (python-docx)."""
    from docx import Document
    from docx.shared import Pt

    document = Document()
    document.styles["Normal"].font.name = "Calibri"
    document.styles["Normal"].font.size = Pt(11)
    document.add_heading(_clean(title) or "Untitled", level=0)
    if keywords:
        par = document.add_paragraph()
        par.add_run("Keywords: ").bold = True
        par.add_run(_clean(", ".join(keywords))).italic = True

    rendered = shortcodes.render(compose_markdown(markdown_text, references_md), "docx")
    builder = _DocxBuilder(document, base_dir, rendered.diagrams)
    builder.feed(rendered.html)
    builder.close()
    document.save(out_path)
