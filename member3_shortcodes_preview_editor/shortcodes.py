"""Shortcode engine (pure Python, no GUI).

Turns a note (Markdown + shortcodes) into HTML.  target="web" is used by the live
preview and the PDF (pictures are inline SVG); target="docx" prepares the HTML for the
Word exporter (pictures are listed in `Rendered.diagrams` and referenced by number).

Block shortcodes  [name options] ... [/name]
    flow  math  note  tip  warning  definition  abstract  compare
    graph  plot  circle  angle  triangle  shape
Single tags       [toc]   [pagebreak]   [date]
Inline pairs      [highlight]..[/highlight]  [sup]..[/sup]  [sub]..[/sub]  [m]..[/m]

Shortcodes inside code (``` blocks and `inline code`) are left untouched.
"""
import datetime
import html as html_lib
import re
from collections import namedtuple

import markdown

import diagrams
import geometry
import mathfmt

Rendered = namedtuple("Rendered", "html diagrams")

BOX_TITLES = {"note": "Note", "tip": "Tip", "warning": "Warning", "abstract": "Abstract"}
DIAGRAM_FUNCS = {
    "graph": diagrams.graph, "plot": diagrams.plot, "circle": geometry.circle,
    "angle": geometry.angle, "triangle": geometry.triangle, "shape": geometry.shape,
}
BLOCK_NAMES = ("flow", "math", "note", "tip", "warning", "definition", "abstract", "compare") + tuple(DIAGRAM_FUNCS)

_BLOCK_RE = re.compile(r"\[(%s)((?:[ \t][^\]]*)?)\](.*?)\[/\1\]" % "|".join(BLOCK_NAMES), re.DOTALL | re.IGNORECASE)
_CODE_RE = re.compile(r"```.*?```|~~~.*?~~~|`[^`\n]*`", re.DOTALL)
_SCRIPT_RE = re.compile(r"<\s*/?\s*script\b[^>]*>", re.IGNORECASE)
_MD_EXTENSIONS = ["fenced_code", "tables", "nl2br", "toc"]


def esc(text):
    return html_lib.escape(str(text), quote=True)


def _plain(text):
    """Remove HTML tags typed inside a shortcode body."""
    return re.sub(r"<[^>]+>", "", text)


def today_text():
    today = datetime.date.today()
    return f"{today.day} {today.strftime('%B %Y')}"


class _Renderer:
    def __init__(self, target):
        self.web = target != "docx"
        self.target = target
        self.blocks = []            # html for placeholders
        self.diagrams = []
        self.codes = []
        self.want_toc = False

    # ------------------------------------------------------ placeholders
    def _block_token(self, html):
        self.blocks.append(html)
        return f"\n\nSCPH{len(self.blocks) - 1}X\n\n"

    def _protect_code(self, text):
        def keep(match):
            self.codes.append(match.group(0))
            return f"SCCODE{len(self.codes) - 1}X"
        return _CODE_RE.sub(keep, text)

    def _restore_code(self, text):
        for index in range(len(self.codes) - 1, -1, -1):
            text = text.replace(f"SCCODE{index}X", self.codes[index])
        return text

    # ---------------------------------------------------------- markdown
    def _md(self, text):
        engine = markdown.Markdown(extensions=_MD_EXTENSIONS,
                                   extension_configs={"toc": {"toc_depth": "1-3"}})
        html = engine.convert(text)
        return html, getattr(engine, "toc_tokens", [])

    def _inner(self, body):
        """Markdown inside a box (inline shortcodes work, nested block shortcodes do not)."""
        html, _tokens = self._md(self._restore_code(self._inline(body.strip())))
        return html

    # ------------------------------------------------------------ inline
    def _inline(self, text):
        text = re.sub(r"\[date\]", today_text(), text, flags=re.IGNORECASE)
        text = re.sub(r"\[highlight\](.*?)\[/highlight\]", r"<mark>\1</mark>", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"\[sup\](.*?)\[/sup\]", r"<sup>\1</sup>", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"\[sub\](.*?)\[/sub\]", r"<sub>\1</sub>", text, flags=re.DOTALL | re.IGNORECASE)

        def inline_math(match):
            expr = _plain(match.group(1))
            if self.web:
                return f'<span class="sc-imath">{mathfmt.math_html(expr)}</span>'
            return f"<em>{esc(mathfmt.math_plain(expr))}</em>"

        return re.sub(r"\[m\](.*?)\[/m\]", inline_math, text, flags=re.DOTALL | re.IGNORECASE)

    # ------------------------------------------------------------ blocks
    def _error(self, name, message):
        return f'<div class="sc-error">⚠ [{esc(name)}]: {esc(message)}</div>'

    def _flow(self, body):
        items = [_plain(i).strip() for i in re.split(r"<br\s*/?>|\n", body) if _plain(i).strip()]
        if not items:
            return ""
        if not self.web:
            return f"<p><strong>{esc('  →  '.join(items))}</strong></p>"
        parts = ['<div class="sc-flow">']
        for index, item in enumerate(items):
            parts.append(f'<div class="sc-step">{esc(item)}</div>')
            if index < len(items) - 1:
                parts.append('<div class="sc-arrow">↓</div>')
        parts.append("</div>")
        return "".join(parts)

    def _math(self, body):
        lines = [_plain(l).strip() for l in self._restore_code(body).splitlines() if _plain(l).strip()]
        if self.web:
            return "".join(f'<div class="sc-math">{mathfmt.math_html(line)}</div>' for line in lines)
        return "".join(f'<p class="sc-math"><em>{esc(mathfmt.math_plain(line))}</em></p>' for line in lines)

    def _box(self, name, attrs, body):
        opts, _pos = diagrams.parse_options(attrs)
        title = opts.get("title") or BOX_TITLES[name]
        return (f'<div class="sc-box sc-{name}"><div class="sc-title">{esc(title)}</div>'
                f'{self._inner(body)}</div>')

    def _definition(self, attrs, body):
        opts, _pos = diagrams.parse_options(attrs)
        term = opts.get("term", "")
        meaning = body
        if "|" in body and not term:
            term, meaning = body.split("|", 1)
        term = term.strip() or "Definition"
        return (f'<div class="sc-box sc-definition"><div class="sc-title">{esc(term)}</div>'
                f'{self._inner(meaning)}</div>')

    def _compare(self, body):
        columns = [c for c in re.split(r"^[ \t]*\|\|\|[ \t]*$", body.strip("\n"), flags=re.MULTILINE) if c.strip()]
        if len(columns) < 2:
            return self._error("compare", "Separate the columns with a line containing only |||")
        cells = [self._inner(c) for c in columns]
        if self.web:
            return '<div class="sc-compare">' + "".join(f'<div class="sc-col">{c}</div>' for c in cells) + "</div>"
        return ('<table class="sc-compare"><tr>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr></table>")

    def _diagram(self, name, attrs, body):
        opts, _pos = diagrams.parse_options(attrs)
        try:
            diagram = DIAGRAM_FUNCS[name](opts, self._restore_code(body))
        except diagrams.DiagramError as error:
            return self._error(name, str(error))
        if self.web:
            return f'<figure class="sc-diagram">{diagram.svg}</figure>'
        self.diagrams.append(diagram)
        return f'<div class="sc-diagram" data-n="{len(self.diagrams) - 1}"></div>'

    def _block(self, match):
        name, attrs, body = match.group(1).lower(), match.group(2) or "", match.group(3)
        if name == "flow":
            html = self._flow(body)
        elif name == "math":
            html = self._math(body)
        elif name in ("note", "tip", "warning", "abstract"):
            html = self._box(name, attrs, body)
        elif name == "definition":
            html = self._definition(attrs, body)
        elif name == "compare":
            html = self._compare(body)
        else:
            html = self._diagram(name, attrs, body)
        return self._block_token(html)

    # --------------------------------------------------------------- toc
    def _toc_html(self, tokens):
        def items(nodes):
            out = []
            for node in nodes:
                if node["level"] > 3:
                    continue
                name, ident = esc(node["name"]), esc(node["id"])
                if self.web:
                    link = (f'<a href="#{ident}" onclick="var t=document.getElementById(\'{ident}\');'
                            f'if(t){{t.scrollIntoView({{behavior:\'smooth\'}});}}return false;">{name}</a>')
                else:
                    link = name
                children = items(node.get("children", []))
                out.append(f"<li>{link}{('<ul>' + children + '</ul>') if children else ''}</li>")
            return "".join(out)

        body = items(tokens)
        if not body:
            return '<div class="sc-toc"><p><em>(no headings yet)</em></p></div>'
        return f'<div class="sc-toc"><p class="sc-toc-title"><strong>Contents</strong></p><ul>{body}</ul></div>'

    # -------------------------------------------------------------- main
    def render(self, text):
        text = _SCRIPT_RE.sub("", text or "")          # never run scripts typed into a note
        text = self._protect_code(text)
        text = _BLOCK_RE.sub(self._block, text)
        text = re.sub(r"\[toc\]", lambda m: self._toc_mark(), text, flags=re.IGNORECASE)
        text = re.sub(r"\[pagebreak\]", lambda m: self._block_token('<div class="sc-pagebreak"><span>page break</span></div>'),
                      text, flags=re.IGNORECASE)
        text = self._inline(text)
        html, tokens = self._md(self._restore_code(text))
        for index, block in enumerate(self.blocks):
            token = f"SCPH{index}X"
            if block == "@@TOC@@":
                block = self._toc_html(tokens)
            html = html.replace(f"<p>{token}</p>", block).replace(token, block)
        return Rendered(html, self.diagrams)

    def _toc_mark(self):
        return self._block_token("@@TOC@@")


_LIST_START = re.compile(r"^([-*+]|\d+[.)])\s")


def add_line_marks(text):
    """Put an invisible <div class="srcln" data-l="N"> before every top-level block of the
    source (N = 0-based line number). The live preview uses them to scroll to the cursor."""
    lines = text.split("\n")
    inside = set()                       # lines strictly inside a shortcode block
    for m in _BLOCK_RE.finditer(text):
        first = text.count("\n", 0, m.start())
        last = text.count("\n", 0, m.end())
        inside.update(range(first + 1, last + 1))
    out, fenced = [], False
    for n, line in enumerate(lines):
        stripped = line.strip()
        fence = stripped.startswith("```") or stripped.startswith("~~~")
        starts_block = (
            not fenced and n not in inside and stripped
            and (n == 0 or not lines[n - 1].strip())
            and not line[0].isspace() and not line.startswith(">")
            and not _LIST_START.match(line)
        )
        if starts_block:
            out.append(f'<div class="srcln" data-l="{n}"></div>\n')
        out.append(line)
        if fence:
            fenced = not fenced
    return "\n".join(out)


def render(text, target="web", line_marks=False):
    """Render a note. target: 'web' (preview / PDF) or 'docx' (input for the Word exporter).
    line_marks=True adds the invisible source-line markers used for scroll sync."""
    if line_marks:
        text = add_line_marks(text or "")
    return _Renderer(target).render(text)
