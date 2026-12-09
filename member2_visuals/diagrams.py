"""Diagram generators (pure Python, no GUI): every function returns an SVG picture.

    graph     bar / line / pie / scatter charts from a small data table
    plot      function graphs  (y = x^2, y = sin(x) ...)  with a SAFE formula evaluator

This file holds the shared drawing helpers, charts and function plots.
The geometry shapes (circle, angle, triangle, shape) are in geometry.py.

Only basic SVG features are used (no CSS, filters or markers) so that Qt can also
turn the pictures into PNG for Word export.
"""
import ast
import html as html_lib
import math
import re
from collections import namedtuple

Diagram = namedtuple("Diagram", "svg width height caption")

FONT = "Segoe UI, Arial, sans-serif"
INK = "#1f2937"
MUTED = "#6b7280"
GRID = "#e5e7eb"
AXIS = "#9ca3af"
PRIMARY = "#4f46e5"
TINT = "#eef2ff"
PALETTE = ["#4f46e5", "#0ea5a4", "#f59e0b", "#ef4444", "#10b981", "#8b5cf6", "#ec4899", "#64748b"]


class DiagramError(ValueError):
    """Bad input for a diagram; the message is shown to the user inside the note."""


# ------------------------------------------------------------------ helpers
def esc(text):
    return html_lib.escape(str(text), quote=True)


def fmt(value, digits=2):
    """Short number: 3 / 3.5 / 3.14 (no trailing zeros, no '-0')."""
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return "?"
    text = f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return "0" if text in ("-0", "") else text


def _tick_label(value):
    if abs(value) >= 1e6 or (0 < abs(value) < 1e-3):
        return f"{value:.2g}"
    return fmt(value, 3)


def parse_options(text):
    """'radius=5 label="Centre O" 60' -> ({'radius': '5', 'label': 'Centre O'}, ['60'])."""
    opts = {}

    def take(match):
        value = next(g for g in (match.group(3), match.group(4), match.group(2)) if g is not None)
        opts[match.group(1)] = value
        return " "

    rest = re.sub(r"""([A-Za-z_][\w-]*)\s*=\s*("([^"]*)"|'([^']*)'|[^\s"']+)""", take, text or "")
    return opts, rest.split()


def _number(value, name):
    match = re.match(r"\s*([-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)", str(value))
    if not match:
        raise DiagramError(f"'{name}' must be a number (got '{value}').")
    number = float(match.group(1))
    if not math.isfinite(number):
        raise DiagramError(f"'{name}' must be a finite number.")
    return number


def _opt_number(opts, names, label):
    for key in names:
        if key in opts:
            return _number(opts[key], label)
    return None


def _flag(opts, name):
    return str(opts.get(name, "")).strip().lower() in ("1", "yes", "true", "on")


def _svg(width, height, parts, label):
    body = "".join(parts)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" class="sc-svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" role="img" aria-label="{esc(label)}" '
        f'style="max-width:{width}px;width:100%;height:auto" font-family="{FONT}">'
        f'<rect width="{width}" height="{height}" fill="#ffffff"/>{body}</svg>'
    )


def _text(x, y, content, size=12, anchor="middle", fill=INK, weight="normal", rotate=None, italic=False):
    transform = f' transform="rotate({fmt(rotate)} {fmt(x)} {fmt(y)})"' if rotate else ""
    style = ' font-style="italic"' if italic else ""
    return (f'<text x="{fmt(x)}" y="{fmt(y)}" font-size="{size}" text-anchor="{anchor}" fill="{fill}" '
            f'font-weight="{weight}"{style}{transform}>{esc(content)}</text>')


def _line(x1, y1, x2, y2, stroke=INK, width=1.5, dash=None):
    dash_attr = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{fmt(x1)}" y1="{fmt(y1)}" x2="{fmt(x2)}" y2="{fmt(y2)}" stroke="{stroke}" '
            f'stroke-width="{width}" stroke-linecap="round"{dash_attr}/>')


def _dot(x, y, r=3.5, fill=INK):
    return f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{r}" fill="{fill}"/>'


def _title(width, title):
    return _text(width / 2, 28, title, size=16, weight="bold") if title else ""


def nice_ticks(lo, hi, count=5):
    """Round tick values covering [lo, hi]."""
    if hi < lo:
        lo, hi = hi, lo
    if hi == lo:
        pad = abs(lo) * 0.1 or 1.0
        lo, hi = lo - pad, hi + pad
    raw = (hi - lo) / max(count, 1)
    magnitude = 10 ** math.floor(math.log10(raw))
    for factor in (1, 2, 2.5, 5, 10):
        step = factor * magnitude
        if step >= raw:
            break
    first = math.floor(lo / step) * step
    ticks, value = [], first
    while value <= hi + step * 0.5 and len(ticks) < 60:
        ticks.append(round(value, 10))
        value += step
    return ticks


class _Frame:
    """Plot rectangle with numeric y (and optionally x) scales."""

    def __init__(self, left, top, right, bottom, ymin, ymax, xmin=None, xmax=None):
        self.left, self.top, self.right, self.bottom = left, top, right, bottom
        self.ymin, self.ymax, self.xmin, self.xmax = ymin, ymax, xmin, xmax

    def y(self, value):
        span = (self.ymax - self.ymin) or 1.0
        return self.bottom - (value - self.ymin) / span * (self.bottom - self.top)

    def x(self, value):
        span = (self.xmax - self.xmin) or 1.0
        return self.left + (value - self.xmin) / span * (self.right - self.left)


def _axes(frame, yticks, xticks=None, xlabel="", ylabel="", width=600, height=360):
    parts = []
    for tick in yticks:
        y = frame.y(tick)
        parts.append(_line(frame.left, y, frame.right, y, GRID, 1))
        parts.append(_text(frame.left - 8, y + 4, _tick_label(tick), 11, "end", MUTED))
    if xticks is not None:
        for tick in xticks:
            x = frame.x(tick)
            parts.append(_line(x, frame.top, x, frame.bottom, GRID, 1))
            parts.append(_text(x, frame.bottom + 18, _tick_label(tick), 11, "middle", MUTED))
    parts.append(_line(frame.left, frame.top, frame.left, frame.bottom, AXIS, 1.5))
    parts.append(_line(frame.left, frame.bottom, frame.right, frame.bottom, AXIS, 1.5))
    if ylabel:
        parts.append(_text(16, (frame.top + frame.bottom) / 2, ylabel, 12, "middle", MUTED, rotate=-90))
    if xlabel:
        parts.append(_text((frame.left + frame.right) / 2, height - 10, xlabel, 12, "middle", MUTED))
    return parts


def _legend(names, x, y):
    parts, cursor = [], x
    for index, name in enumerate(names):
        color = PALETTE[index % len(PALETTE)]
        parts.append(f'<rect x="{fmt(cursor)}" y="{fmt(y - 9)}" width="12" height="12" rx="2" fill="{color}"/>')
        parts.append(_text(cursor + 17, y + 2, name, 12, "start"))
        cursor += 30 + 7 * len(name)
    return parts


def _short(label, limit=16):
    label = str(label)
    return label if len(label) <= limit else label[:limit - 1] + "…"


# -------------------------------------------------------------------- graph
def _parse_table(body):
    series, rows = None, []
    for raw in (body or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("series:"):
            series = [s.strip() for s in line.split(":", 1)[1].split(",") if s.strip()]
            continue
        if ":" not in line:
            raise DiagramError(f"Use 'Label: value' on each line (problem line: '{line}').")
        label, values = line.rsplit(":", 1)
        numbers = [_number(v.replace("%", ""), label.strip() or "value")
                   for v in re.split(r"[,\s]+", values.strip()) if v]
        if not numbers:
            raise DiagramError(f"No value for '{label.strip()}'.")
        rows.append((label.strip(), numbers))
    if not rows:
        raise DiagramError("No data. Write one 'Label: value' per line.")
    count = max(len(values) for _l, values in rows)
    if any(len(values) != count for _l, values in rows):
        raise DiagramError("Every line needs the same number of values.")
    if series is None or len(series) != count:
        series = [f"Series {i + 1}" for i in range(count)] if count > 1 else [""]
    return series, rows


def _scatter(opts, body):
    points = []
    for raw in (body or "").splitlines():
        line = raw.strip()
        if not line:
            continue
        numbers = [t for t in re.split(r"[,\s;]+", line.split(":")[-1].strip()) if t]
        if len(numbers) < 2:
            raise DiagramError(f"Scatter data needs 'x, y' on each line (problem line: '{line}').")
        points.append((_number(numbers[0], "x"), _number(numbers[1], "y")))
    if not points:
        raise DiagramError("No data. Write 'x, y' on each line.")
    width, height = 600, 360
    title = opts.get("title", "")
    left, right, top, bottom = 64, width - 24, 54 if title else 28, height - 62
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    yticks, xticks = nice_ticks(min(ys), max(ys)), nice_ticks(min(xs), max(xs))
    frame = _Frame(left, top, right, bottom, yticks[0], yticks[-1], xticks[0], xticks[-1])
    parts = [_title(width, title)] + _axes(frame, yticks, xticks, opts.get("xlabel", ""),
                                           opts.get("ylabel", ""), width, height)
    if _flag(opts, "trend") and len(points) >= 2:
        n = len(points)
        mean_x, mean_y = sum(xs) / n, sum(ys) / n
        sxx = sum((x - mean_x) ** 2 for x in xs)
        if sxx > 0:
            slope = sum((x - mean_x) * (y - mean_y) for x, y in points) / sxx
            intercept = mean_y - slope * mean_x
            syy = sum((y - mean_y) ** 2 for y in ys)
            r2 = 1.0 if syy == 0 else (sum((x - mean_x) * (y - mean_y) for x, y in points) ** 2) / (sxx * syy)
            x0, x1 = frame.xmin, frame.xmax
            y0, y1 = slope * x0 + intercept, slope * x1 + intercept
            clamp = lambda v: min(max(v, frame.ymin), frame.ymax)
            parts.append(_line(frame.x(x0), frame.y(clamp(y0)), frame.x(x1), frame.y(clamp(y1)),
                               PALETTE[3], 2, "6 4"))
            sign = "+" if intercept >= 0 else "−"
            parts.append(_text(right - 4, top + 14, f"y = {fmt(slope)}x {sign} {fmt(abs(intercept))}   (R² = {fmt(r2, 3)})",
                               11, "end", PALETTE[3]))
    for x, y in points:
        parts.append(f'<circle cx="{fmt(frame.x(x))}" cy="{fmt(frame.y(y))}" r="4.5" fill="{PALETTE[0]}" '
                     f'fill-opacity="0.8" stroke="#ffffff" stroke-width="1"/>')
    return Diagram(_svg(width, height, parts, title or "Scatter plot"), width, height, title or "Scatter plot")


def _pie(opts, series, rows):
    title = opts.get("title", "")
    values = [r[1][0] for r in rows]
    if any(v < 0 for v in values):
        raise DiagramError("A pie chart cannot have negative values.")
    total = sum(values)
    if total <= 0:
        raise DiagramError("A pie chart needs at least one value above 0.")
    width, height = 600, 360
    cx, cy, radius = 190, 200 if title else 185, 120
    parts = [_title(width, title)]
    angle = -math.pi / 2
    for index, ((label, _v), value) in enumerate(zip(rows, values)):
        share = value / total
        color = PALETTE[index % len(PALETTE)]
        if share >= 0.9999:
            parts.append(f'<circle cx="{cx}" cy="{cy}" r="{radius}" fill="{color}"/>')
        elif share > 0:
            end = angle + share * 2 * math.pi
            x1, y1 = cx + radius * math.cos(angle), cy + radius * math.sin(angle)
            x2, y2 = cx + radius * math.cos(end), cy + radius * math.sin(end)
            large = 1 if share > 0.5 else 0
            parts.append(f'<path d="M {cx} {cy} L {fmt(x1)} {fmt(y1)} A {radius} {radius} 0 {large} 1 '
                         f'{fmt(x2)} {fmt(y2)} Z" fill="{color}" stroke="#ffffff" stroke-width="2"/>')
        if share >= 0.06:
            mid = angle + share * math.pi
            parts.append(_text(cx + radius * 0.65 * math.cos(mid), cy + radius * 0.65 * math.sin(mid) + 4,
                               f"{fmt(share * 100, 1)}%", 12, "middle", "#ffffff", "bold"))
        angle += share * 2 * math.pi
        ly = 80 + index * 24
        if index < 11:
            parts.append(f'<rect x="360" y="{ly}" width="14" height="14" rx="3" fill="{color}"/>')
            parts.append(_text(382, ly + 12, f"{_short(label, 22)}  ({fmt(value)})", 13, "start"))
    if len(rows) > 11:
        parts.append(_text(360, 80 + 11 * 24 + 12, f"… and {len(rows) - 11} more", 12, "start", MUTED))
    return Diagram(_svg(width, height, parts, title or "Pie chart"), width, height, title or "Pie chart")


def graph(opts, body):
    kind = (opts.get("type") or "bar").lower()
    if kind not in ("bar", "line", "pie", "scatter"):
        raise DiagramError("type must be bar, line, pie or scatter.")
    if kind == "scatter":
        return _scatter(opts, body)
    series, rows = _parse_table(body)
    if kind == "pie":
        return _pie(opts, series, rows)

    width, height = 600, 360
    title = opts.get("title", "")
    legend = len(series) > 1
    left, right = 64, width - 24
    top = (54 if title else 28) + (22 if legend else 0)
    rotate = len(rows) > 7 or (len(rows) > 4 and max(len(r[0]) for r in rows) > 10)
    bottom = height - (92 if rotate else 62) - (0 if not opts.get("xlabel") else 8)
    allv = [v for _l, values in rows for v in values]
    lo, hi = (min(0, min(allv)), max(0, max(allv))) if kind == "bar" else (min(allv), max(allv))
    yticks = nice_ticks(lo, hi)
    frame = _Frame(left, top, right, bottom, yticks[0], yticks[-1])
    parts = [_title(width, title)]
    if legend:
        parts += _legend(series, left, (54 if title else 28) + 6)
    parts += _axes(frame, yticks, None, opts.get("xlabel", ""), opts.get("ylabel", ""), width, height)

    n, m = len(rows), len(series)
    group = (right - left) / n
    show_values = n * m <= 14
    if kind == "bar":
        bar_w = min(group * 0.72 / m, 64)
        zero = frame.y(0)
        for i, (_label, values) in enumerate(rows):
            start = left + group * i + (group - bar_w * m) / 2
            for j, value in enumerate(values):
                x, y = start + bar_w * j, frame.y(value)
                top_y, h = min(y, zero), abs(zero - y)
                parts.append(f'<rect x="{fmt(x)}" y="{fmt(top_y)}" width="{fmt(bar_w - 2)}" height="{fmt(max(h, 0.5))}" '
                             f'rx="2" fill="{PALETTE[j % len(PALETTE)]}"/>')
                if show_values:
                    ty = y - 5 if value >= 0 else y + 14
                    parts.append(_text(x + (bar_w - 2) / 2, ty, fmt(value), 11, "middle", INK))
    else:
        for j in range(m):
            color = PALETTE[j % len(PALETTE)]
            pts = [(left + group * (i + 0.5), frame.y(rows[i][1][j])) for i in range(n)]
            parts.append('<polyline fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="round" points="%s"/>'
                         % (color, " ".join(f"{fmt(x)},{fmt(y)}" for x, y in pts)))
            for i, (x, y) in enumerate(pts):
                parts.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="4" fill="{color}" stroke="#ffffff" stroke-width="1.5"/>')
                if show_values and m == 1:
                    parts.append(_text(x, y - 10, fmt(rows[i][1][j]), 11, "middle", INK))
    for i, (label, _values) in enumerate(rows):
        x = left + group * (i + 0.5)
        if rotate:
            parts.append(_text(x + 4, bottom + 16, _short(label), 11, "end", MUTED, rotate=-35))
        else:
            parts.append(_text(x, bottom + 18, _short(label, 14), 12, "middle", MUTED))
    caption = title or ("Bar chart" if kind == "bar" else "Line chart")
    return Diagram(_svg(width, height, parts, caption), width, height, caption)


# --------------------------------------------------------------------- plot
_FUNCS = {
    "sin": math.sin, "cos": math.cos, "tan": math.tan, "asin": math.asin, "acos": math.acos,
    "atan": math.atan, "sinh": math.sinh, "cosh": math.cosh, "tanh": math.tanh, "sqrt": math.sqrt,
    "abs": abs, "ln": math.log, "log": math.log10, "log2": math.log2, "exp": math.exp,
    "floor": math.floor, "ceil": math.ceil,
}
_CONSTS = {"pi": math.pi, "e": math.e}
_ALLOWED_NODES = (ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant, ast.Name, ast.Call, ast.Load,
                  ast.Add, ast.Sub, ast.Mult, ast.Div, ast.Pow, ast.Mod, ast.USub, ast.UAdd)


class _ToFloat(ast.NodeTransformer):
    """All numbers become floats, so 9**9**9 overflows quickly instead of freezing the app."""

    def visit_Constant(self, node):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise DiagramError("Only numbers are allowed in a formula.")
        return ast.copy_location(ast.Constant(float(node.value)), node)


def compile_formula(expression, variables=("x",)):
    """Compile a formula such as '2x^2 - 3sin(x)' into a safe function f(x)."""
    text = expression.strip().replace("^", "**").replace("π", "pi")
    text = re.sub(r"(?<![\w.])(\d+(?:\.\d+)?)\s*(?=[A-Za-z(])", r"\1*", text)     # 2x -> 2*x
    text = re.sub(r"\)\s*(?=[\w(])", ")*", text)                                  # )x -> )*x
    text = re.sub(r"\b([x])\s*(?=\()", r"\1*", text)                              # x( -> x*(
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError:
        raise DiagramError(f"Cannot read the formula '{expression.strip()}'.") from None
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            raise DiagramError(f"'{expression.strip()}' uses something that is not allowed in a formula.")
        if isinstance(node, ast.Name) and node.id not in variables and node.id not in _CONSTS \
                and node.id not in _FUNCS:
            raise DiagramError(f"Unknown name '{node.id}' in '{expression.strip()}'.")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCS \
                    or len(node.args) != 1 or node.keywords:
                raise DiagramError(f"Unknown function in '{expression.strip()}'.")
    tree = ast.fix_missing_locations(_ToFloat().visit(tree))
    code = compile(tree, "<formula>", "eval")
    env = {"__builtins__": {}, **_FUNCS, **_CONSTS}

    def evaluate(**values):
        return eval(code, env, dict(values))      # safe: whitelisted AST, no builtins

    return evaluate


def _y_values(func, xs):
    values = []
    for x in xs:
        try:
            y = func(x=x)
            values.append(float(y) if math.isfinite(y) and abs(y) < 1e12 else None)
        except (ValueError, ZeroDivisionError, OverflowError, TypeError):
            values.append(None)
    return values


def plot(opts, body):
    functions, xmin, xmax = [], -10.0, 10.0
    for part in re.split(r"[;\n,]+", body or ""):
        part = part.strip()
        if not part:
            continue
        rng = re.match(r"^x\s*=\s*(.+?)\s*\.\.\s*(.+)$", part)
        if rng:
            xmin = compile_formula(rng.group(1), ())()
            xmax = compile_formula(rng.group(2), ())()
            continue
        fn = re.match(r"^(?:y|[a-z])\s*(?:\(\s*x\s*\))?\s*=\s*(.+)$", part)
        expression = fn.group(1) if fn else part
        functions.append((expression.strip(), compile_formula(expression)))
    if not functions:
        raise DiagramError("Write a formula, e.g.  y = x^2  and  x = -3..3")
    if len(functions) > 6:
        raise DiagramError("At most 6 formulas per plot.")
    if not (math.isfinite(xmin) and math.isfinite(xmax)) or xmax <= xmin or max(abs(xmin), abs(xmax)) > 1e6:
        raise DiagramError("The x range must be like  x = -3..3  (first number smaller).")

    steps = 400
    xs = [xmin + (xmax - xmin) * i / steps for i in range(steps + 1)]
    curves = [(label, _y_values(func, xs)) for label, func in functions]
    finite = sorted(y for _l, ys in curves for y in ys if y is not None)
    if not finite:
        raise DiagramError("The formula has no values in this x range.")
    lo, hi = finite[0], finite[-1]
    if len(finite) > 20:                                                    # tan(x), 1/x ... spikes
        qlo, qhi = finite[int(len(finite) * 0.08)], finite[int(len(finite) * 0.92) - 1]
        core = max(qhi - qlo, 1e-9)
        if (hi - lo) > 12 * core:
            lo, hi = qlo - 0.4 * core, qhi + 0.4 * core
    if hi - lo < 1e-9:
        lo, hi = lo - 1, hi + 1

    width, height = 600, 380
    title = opts.get("title", "")
    legend = len(curves) > 1
    top = (54 if title else 28) + (22 if legend else 0)
    yticks = nice_ticks(lo, hi)
    xticks = [t for t in nice_ticks(xmin, xmax) if xmin - 1e-9 <= t <= xmax + 1e-9]
    frame = _Frame(64, top, width - 24, height - 62, yticks[0], yticks[-1], xmin, xmax)
    parts = [_title(width, title)]
    if legend:
        parts += _legend([f"y = {label}" for label, _ in curves], 64, (54 if title else 28) + 6)
    parts += _axes(frame, yticks, xticks, opts.get("xlabel", "x"), opts.get("ylabel", "y"), width, height)
    if frame.ymin < 0 < frame.ymax:
        parts.append(_line(frame.left, frame.y(0), frame.right, frame.y(0), "#6b7280", 1.2))
    if frame.xmin < 0 < frame.xmax:
        parts.append(_line(frame.x(0), frame.top, frame.x(0), frame.bottom, "#6b7280", 1.2))

    span = frame.ymax - frame.ymin
    for index, (_label, ys) in enumerate(curves):
        color = PALETTE[index % len(PALETTE)]
        segment, segments, prev = [], [], None
        for x, y in zip(xs, ys):
            inside = y is not None and frame.ymin - span * 0.02 <= y <= frame.ymax + span * 0.02
            jump = prev is not None and y is not None and abs(y - prev) > span * 0.7
            if inside and not jump:
                segment.append((frame.x(x), frame.y(y)))
            else:
                if len(segment) > 1:
                    segments.append(segment)
                segment = [(frame.x(x), frame.y(y))] if inside else []
            prev = y
        if len(segment) > 1:
            segments.append(segment)
        for seg in segments:
            parts.append('<polyline fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="round" points="%s"/>'
                         % (color, " ".join(f"{fmt(px)},{fmt(py)}" for px, py in seg)))
    caption = title or ("Plot of y = " + curves[0][0] if len(curves) == 1 else "Function plot")
    return Diagram(_svg(width, height, parts, caption), width, height, caption)
