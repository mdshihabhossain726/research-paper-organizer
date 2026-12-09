"""Markdown live preview engine.

* render_markdown_html(text)  : Markdown -> HTML incl. all shortcodes (shortcodes.py)
                               (pure Python, no GUI - easy to unit-test)
* PreviewMixin                : pushes that HTML into the QWebEngineView and keeps
                               the preview scrolled in sync with the editor
"""
import os

from PyQt6.QtCore import QUrl

import shortcodes


PREVIEW_CSS = """
.srcln { height: 0; margin: 0; padding: 0; border: 0; overflow: hidden; }
html { scroll-behavior: smooth; }
body {
    margin: 0;
    padding: 24px 28px 40px 28px;
    font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
    font-size: 15px;
    line-height: 1.7;
    color: #1f2937;
    background: #ffffff;
}
h1, h2, h3, h4 { color: #111827; font-weight: 700; line-height: 1.3; margin: 1.5em 0 0.6em 0; }
h1 { font-size: 28px; padding-bottom: 0.3em; border-bottom: 2px solid #e5e7eb; }
h2 { font-size: 22px; padding-bottom: 0.25em; border-bottom: 1px solid #e5e7eb; }
h3 { font-size: 18px; }
h4 { font-size: 16px; }
p { margin: 0 0 14px 0; }
a { color: #4f46e5; text-decoration: none; }
ul, ol { padding-left: 24px; margin: 0 0 14px 0; }
li { margin-bottom: 4px; }
hr { border: none; border-top: 1px solid #e5e7eb; margin: 28px 0; }

p:has(img) {
    text-align: center;
    margin: 22px 0;
    background: #f9fafb;
    padding: 14px;
    border: 1px solid #e5e7eb;
    border-radius: 10px;
}
img {
    max-width: 80%;
    max-height: 400px;
    height: auto;
    border-radius: 8px;
    box-shadow: 0 2px 8px rgba(0, 0, 0, 0.08);
    display: block;
    margin: 0 auto;
}
figcaption {
    font-size: 13px;
    color: #6b7280;
    margin-top: 8px;
    font-style: italic;
    text-align: center;
}

code {
    background: #f3f4f6;
    color: #be185d;
    padding: 2px 6px;
    border-radius: 4px;
    font-family: 'Cascadia Code', Consolas, monospace;
    font-size: 88%;
}
pre {
    background: #0f172a;
    color: #e2e8f0;
    padding: 14px 16px;
    border-radius: 10px;
    overflow-x: auto;
    font-family: 'Cascadia Code', Consolas, monospace;
    font-size: 13px;
    line-height: 1.5;
}
pre code { background: none; color: inherit; padding: 0; font-size: 100%; }

blockquote {
    border-left: 4px solid #6366f1;
    background: #f8fafc;
    margin: 16px 0;
    padding: 10px 16px;
    color: #475569;
    border-radius: 0 8px 8px 0;
}
blockquote p:last-child { margin-bottom: 0; }

table { border-collapse: collapse; width: 100%; margin: 16px 0; font-size: 14px; }
th, td { border: 1px solid #e5e7eb; padding: 8px 12px; text-align: left; }
th { background: #f9fafb; font-weight: 600; }
tr:nth-child(even) td { background: #fcfcfd; }

/* ---- shortcodes ---- */
mark { background: #fde68a; padding: 0 3px; border-radius: 3px; }
sup, sub { line-height: 0; }
.sc-flow { display: flex; flex-direction: column; align-items: center; margin: 25px 0; }
.sc-step { font-weight: 600; font-size: 16px; color: #111827; text-align: center; padding: 8px 18px; background: #eef2ff; border-radius: 8px; }
.sc-arrow { font-size: 20px; color: #6366f1; margin: 4px 0; text-align: center; line-height: 1; }
.sc-math { text-align: center; font-family: 'Times New Roman', serif; font-size: 19px; font-style: italic; margin: 18px 0; }
.sc-imath { font-family: 'Times New Roman', serif; font-style: italic; font-size: 1.08em; }
.mf { display: inline-flex; flex-direction: column; align-items: center; vertical-align: middle; text-align: center; margin: 0 4px; }
.mf-n { border-bottom: 1.5px solid currentColor; padding: 0 6px 2px 6px; }
.mf-d { padding: 2px 6px 0 6px; }
.msqrt { white-space: nowrap; }
.msqrt-b { border-top: 1.5px solid currentColor; padding: 0 2px; margin-left: 1px; }
.sc-box { margin: 18px 0; padding: 12px 16px; border-radius: 10px; border-left: 5px solid #6366f1; background: #eef2ff; }
.sc-box > :last-child { margin-bottom: 0; }
.sc-title { font-weight: 700; font-size: 13px; letter-spacing: .04em; text-transform: uppercase; margin-bottom: 6px; color: #3730a3; }
.sc-tip { background: #ecfdf5; border-left-color: #10b981; }
.sc-tip .sc-title { color: #047857; }
.sc-warning { background: #fffbeb; border-left-color: #f59e0b; }
.sc-warning .sc-title { color: #b45309; }
.sc-definition { background: #f5f3ff; border-left-color: #8b5cf6; }
.sc-definition .sc-title { color: #6d28d9; text-transform: none; font-size: 16px; letter-spacing: 0; }
.sc-abstract { background: #f8fafc; border-left-color: #64748b; font-style: italic; }
.sc-abstract .sc-title { color: #334155; font-style: normal; }
.sc-compare { display: flex; gap: 16px; margin: 18px 0; }
.sc-col { flex: 1; border: 1px solid #e5e7eb; border-radius: 10px; padding: 12px 16px; background: #fafafa; min-width: 0; }
.sc-col > :first-child { margin-top: 0; }
.sc-col > :last-child { margin-bottom: 0; }
.sc-diagram { margin: 20px 0; text-align: center; }
.sc-diagram svg { max-width: 100%; height: auto; border: 1px solid #e5e7eb; border-radius: 10px; }
.sc-error { margin: 14px 0; padding: 10px 14px; border-radius: 8px; background: #fef2f2; border: 1px solid #fecaca; color: #b91c1c; font-size: 14px; }
.sc-toc { margin: 18px 0; padding: 12px 18px; background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 10px; }
.sc-toc p { margin: 0 0 6px 0; }
.sc-toc ul { margin: 4px 0 4px 18px; padding: 0; }
.sc-toc a { color: #4338ca; text-decoration: none; }
.sc-pagebreak { border-top: 2px dashed #cbd5e1; margin: 30px 0; text-align: center; height: 0; page-break-after: always; break-after: page; }
.sc-pagebreak span { position: relative; top: -11px; background: #ffffff; padding: 0 10px; color: #94a3b8; font-size: 12px; }
"""

PREVIEW_SHELL = """<!DOCTYPE html>
<html>
<head>
    <meta charset="utf-8">
    <style>__CSS__</style>
</head>
<body>
    <div id="content"></div>
</body>
</html>
""".replace("__CSS__", PREVIEW_CSS)


def render_markdown_html(text, line_marks=False):
    """Convert note text (Markdown + shortcodes) to an HTML string (see shortcodes.py)."""
    return shortcodes.render(text, "web", line_marks).html


class PreviewMixin:
    def setup_initial_preview_html(self):
        base_path = QUrl.fromLocalFile(os.getcwd() + "/")
        # The page must be loaded before its #content element exists; draw the note afterwards.
        self._preview_ready = False
        self.preview_view.loadFinished.connect(self._on_preview_loaded)
        self.preview_view.setHtml(PREVIEW_SHELL, baseUrl=base_path)

    def _on_preview_loaded(self, ok):
        self._preview_ready = bool(ok)
        self.update_live_preview()

    def sync_scroll_with_cursor(self):
        """Scroll the preview to the place that matches the editor cursor line."""
        if not getattr(self, "_preview_ready", False):
            return
        line = self.editor.textCursor().blockNumber()
        total = max(getattr(self, "_preview_total_lines", 0), line + 1)
        js = """
        (function (L, TOTAL) {
            var marks = Array.prototype.slice.call(document.querySelectorAll('#content .srcln'));
            if (!marks.length) { return; }
            var cur = null, next = null;
            for (var i = 0; i < marks.length; i++) {
                if (parseInt(marks[i].dataset.l, 10) <= L) { cur = marks[i]; next = marks[i + 1] || null; }
                else { break; }
            }
            if (!cur) { window.scrollTo({ top: 0, behavior: 'smooth' }); return; }
            var top = function (el) { return el.getBoundingClientRect().top + window.scrollY; };
            var y0 = top(cur), l0 = parseInt(cur.dataset.l, 10), y1, l1;
            if (next) { y1 = top(next); l1 = parseInt(next.dataset.l, 10); }
            else { y1 = document.getElementById('content').getBoundingClientRect().bottom + window.scrollY; l1 = TOTAL; }
            var f = l1 > l0 ? Math.min(1, Math.max(0, (L - l0) / (l1 - l0))) : 0;
            var y = y0 + (y1 - y0) * f;
            window.scrollTo({ top: Math.max(0, y - window.innerHeight * 0.3), behavior: 'smooth' });
        })(%d, %d);
        """ % (line, total)
        self.preview_view.page().runJavaScript(js)

    def update_live_preview(self):
        if not getattr(self, "_preview_ready", False):
            return
        text = self.editor.toPlainText()
        references_md = getattr(self, "_references_md", "")
        if references_md:
            text = text.rstrip() + "\n\n" + references_md      # '## References' list of this note
        self._preview_total_lines = len(text.split("\n"))
        html_body = render_markdown_html(text, line_marks=True)

        # Escape for a JavaScript template literal. Newlines are kept so code blocks keep their line breaks.
        escaped_html = (
            html_body.replace('\r', '')
            .replace('\\', '\\\\')
            .replace('`', '\\`')
            .replace('$', '\\$')
        )

        js_update = f"""
        document.getElementById('content').innerHTML = `{escaped_html}`;

        document.querySelectorAll('#content img').forEach((img, index) => {{
            if (!img.nextElementSibling || img.nextElementSibling.tagName !== 'FIGCAPTION') {{
                const caption = document.createElement('figcaption');
                const altText = img.getAttribute('alt') || 'Figure';
                caption.innerText = `Figure ${{index + 1}}: ${{altText}}`;
                img.after(caption);
            }}
        }});
        """
        self.preview_view.page().runJavaScript(js_update)
        self.sync_scroll_with_cursor()
