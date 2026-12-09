"""Geometry diagrams (pure Python, no GUI): every function returns a Diagram with an SVG picture.

    circle    circle with radius / diameter, optional area + circumference
    angle     an angle in degrees with arc and label
    triangle  triangle from three sides (SSS) or two sides + the angle between them (SAS)
    shape     rectangle, square, ellipse, regular polygon

Shared helpers (_svg, _text, ...) come from diagrams.py.
"""
import math

from diagrams import (
    INK, MUTED, PALETTE, PRIMARY, TINT, Diagram, DiagramError,
    _dot, _flag, _line, _number, _opt_number, _svg, _text, _title, fmt, parse_options,
)


# ------------------------------------------------------------------- circle
def circle(opts, body):
    options, _pos = parse_options(body)
    options = {**opts, **options}
    radius = _opt_number(options, ("radius", "r"), "radius")
    diameter = _opt_number(options, ("diameter", "d"), "diameter")
    if radius is None and diameter is not None:
        radius = diameter / 2
    if radius is not None and radius <= 0:
        raise DiagramError("The radius must be greater than 0.")
    unit = options.get("unit", "")
    suffix = f" {unit}" if unit else ""
    show = options.get("show", "diameter" if diameter is not None and "radius" not in options else "radius").lower()
    info = _flag(options, "info") and radius is not None
    width, height = 420, 330 if info else 290
    cx, cy, rad = 210, 140, 105
    parts = [_title(width, options.get("title", ""))]
    cy += 14 if options.get("title") else 0
    parts.append(f'<circle cx="{cx}" cy="{cy}" r="{rad}" fill="{TINT}" stroke="{PRIMARY}" stroke-width="3"/>')
    label = options.get("label", "O")
    if show == "diameter":
        parts.append(_line(cx - rad, cy, cx + rad, cy, PALETTE[3], 2.5))
        parts += [_dot(cx - rad, cy, 4, PALETTE[3]), _dot(cx + rad, cy, 4, PALETTE[3])]
        value = f"d = {fmt(radius * 2)}{suffix}" if radius is not None else "d"
        parts.append(_text(cx, cy - 10, value, 14, "middle", PALETTE[3], "bold"))
    elif show != "none":
        angle = math.radians(35)
        ex, ey = cx + rad * math.cos(angle), cy - rad * math.sin(angle)
        parts.append(_line(cx, cy, ex, ey, PALETTE[3], 2.5))
        parts.append(_dot(ex, ey, 4, PALETTE[3]))
        value = f"r = {fmt(radius)}{suffix}" if radius is not None else "r"
        parts.append(_text(cx + rad * 0.5 * math.cos(angle) + 6, cy - rad * 0.5 * math.sin(angle) - 12,
                           value, 14, "start", PALETTE[3], "bold"))
    parts.append(_dot(cx, cy, 4, INK))
    parts.append(_text(cx - 12, cy + 20, label, 15, "middle", INK, "bold", italic=True))
    if info:
        circumference, area = 2 * math.pi * radius, math.pi * radius ** 2
        parts.append(_text(cx, height - 36, f"Circumference = 2πr = {fmt(circumference)}{suffix}", 13, "middle", MUTED))
        parts.append(_text(cx, height - 16, f"Area = πr² = {fmt(area)}{suffix + '²' if unit else ''}", 13, "middle", MUTED))
    caption = options.get("title") or "Circle"
    return Diagram(_svg(width, height, parts, caption), width, height, caption)


# -------------------------------------------------------------------- angle
def angle(opts, body):
    options, positional = parse_options(body)
    options = {**opts, **options}
    raw = positional[0] if positional else options.get("deg") or options.get("angle") or options.get("degrees")
    if raw is None:
        raise DiagramError("Write the angle in degrees, e.g. [angle]60[/angle].")
    degrees = _number(raw, "angle")
    if not 0 < degrees < 360:
        raise DiagramError("The angle must be between 0 and 360 degrees.")
    theta = math.radians(degrees)
    width, height = 380, 330
    vx, vy = 110, 165
    parts = [_title(width, options.get("title", ""))]
    ex, ey = vx + 160 * math.cos(theta), vy - 160 * math.sin(theta)
    parts += [_line(vx, vy, vx + 220, vy, INK, 2.5), _line(vx, vy, ex, ey, INK, 2.5)]
    arc_r = 46
    if abs(degrees - 90) < 1e-9:
        s = 24
        parts.append(f'<polyline fill="none" stroke="{PRIMARY}" stroke-width="2.5" points="{vx + s},{vy} {vx + s},{vy - s} {vx},{vy - s}"/>')
    else:
        sx, sy = vx + arc_r, vy
        ax, ay = vx + arc_r * math.cos(theta), vy - arc_r * math.sin(theta)
        large = 1 if degrees > 180 else 0
        parts.append(f'<path d="M {sx} {sy} A {arc_r} {arc_r} 0 {large} 0 {fmt(ax)} {fmt(ay)}" fill="{TINT}" '
                     f'stroke="{PRIMARY}" stroke-width="2.5"/>')
    mid = theta / 2
    label_r = 78 if degrees > 25 else 96
    label = options.get("label") or f"{fmt(degrees)}°"
    parts.append(_text(vx + label_r * math.cos(mid), vy - label_r * math.sin(mid) + 5, label, 16, "middle", PRIMARY, "bold"))
    parts.append(_dot(vx, vy, 4.5, INK))
    kind = ("Acute angle" if degrees < 90 else "Right angle" if abs(degrees - 90) < 1e-9 else
            "Obtuse angle" if degrees < 180 else "Straight angle" if abs(degrees - 180) < 1e-9 else "Reflex angle")
    parts.append(_text(12, 22, kind, 13, "start", MUTED))
    caption = options.get("title") or f"{kind} ({fmt(degrees)}°)"
    return Diagram(_svg(width, height, parts, caption), width, height, caption)


# ----------------------------------------------------------------- triangle
def _solve_triangle(options):
    sides = {k: _opt_number(options, (k,), k) for k in ("a", "b", "c")}
    angles = {k: _opt_number(options, (k,), k) for k in ("A", "B", "C")}
    given = {k: v for k, v in sides.items() if v is not None}
    if any(v <= 0 for v in given.values()):
        raise DiagramError("Sides must be greater than 0.")
    right = _flag(options, "right")
    if len(given) == 2 and right:
        if "c" in given:          # one leg + hypotenuse
            leg_name = "a" if "a" in given else "b"
            if given["c"] <= given[leg_name]:
                raise DiagramError("The hypotenuse c must be longer than the other side.")
            other = "b" if leg_name == "a" else "a"
            given[other] = math.sqrt(given["c"] ** 2 - given[leg_name] ** 2)
        else:
            given["c"] = math.hypot(given["a"], given["b"])
    elif len(given) == 2:
        pairs = {("a", "b"): "C", ("b", "c"): "A", ("a", "c"): "B"}
        key = tuple(sorted(given))
        included = pairs[key]
        degrees = angles.get(included)
        if degrees is None:
            raise DiagramError(f"With two sides, also give the angle between them: {included}=60 "
                               f"(or right=yes for a right triangle).")
        if not 0 < degrees < 180:
            raise DiagramError("The angle must be between 0 and 180 degrees.")
        s1, s2 = (given[k] for k in key)
        third = math.sqrt(s1 ** 2 + s2 ** 2 - 2 * s1 * s2 * math.cos(math.radians(degrees)))
        given[({"a", "b", "c"} - set(key)).pop()] = third
    if len(given) != 3:
        raise DiagramError("Give three sides (a=3 b=4 c=5) or two sides and the angle between them.")
    a, b, c = given["a"], given["b"], given["c"]
    if a + b <= c * (1 + 1e-12) or a + c <= b * (1 + 1e-12) or b + c <= a * (1 + 1e-12):
        raise DiagramError("These sides cannot form a triangle (each side must be shorter than the other two together).")
    return a, b, c


def triangle(opts, body):
    options, _pos = parse_options(body)
    options = {**opts, **options}
    a, b, c = _solve_triangle(options)
    unit = options.get("unit", "")
    suffix = f" {unit}" if unit else ""
    # A=(0,0) B=(c,0), C found from the other two sides
    cx_ = (b * b + c * c - a * a) / (2 * c)
    cy_ = math.sqrt(max(b * b - cx_ * cx_, 0))
    pts = {"A": (0.0, 0.0), "B": (c, 0.0), "C": (cx_, cy_)}
    width, height = 460, 340
    box_l, box_r, box_t, box_b = 80, width - 80, 70 if options.get("title") else 50, height - 85
    scale = min((box_r - box_l) / c, (box_b - box_t) / max(cy_, 1e-9))
    ox = box_l + ((box_r - box_l) - c * scale) / 2
    oy = box_b - ((box_b - box_t) - cy_ * scale) / 2
    P = {k: (ox + x * scale, oy - y * scale) for k, (x, y) in pts.items()}
    centroid = (sum(p[0] for p in P.values()) / 3, sum(p[1] for p in P.values()) / 3)
    parts = [_title(width, options.get("title", ""))]
    poly = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in (P["A"], P["B"], P["C"]))
    parts.append(f'<polygon points="{poly}" fill="{TINT}" stroke="{PRIMARY}" stroke-width="3" stroke-linejoin="round"/>')

    def outward(point, dist):
        dx, dy = point[0] - centroid[0], point[1] - centroid[1]
        norm = math.hypot(dx, dy) or 1
        return point[0] + dx / norm * dist, point[1] + dy / norm * dist

    for name, point in P.items():
        lx, ly = outward(point, 18)
        parts.append(_text(lx, ly + 5, name, 16, "middle", INK, "bold", italic=True))
    sides = {"a": (P["B"], P["C"], a), "b": (P["A"], P["C"], b), "c": (P["A"], P["B"], c)}
    for name, (p, q, value) in sides.items():
        mid = ((p[0] + q[0]) / 2, (p[1] + q[1]) / 2)
        lx, ly = outward(mid, 20)
        parts.append(_text(lx, ly + 4, f"{name} = {fmt(value)}{suffix}", 13, "middle", PALETTE[3], "bold"))
    ang_a = math.degrees(math.acos(max(-1, min(1, (b * b + c * c - a * a) / (2 * b * c)))))
    ang_b = math.degrees(math.acos(max(-1, min(1, (a * a + c * c - b * b) / (2 * a * c)))))
    ang_c = 180 - ang_a - ang_b
    for name, value, here, n1, n2 in (("A", ang_a, P["A"], P["B"], P["C"]), ("B", ang_b, P["B"], P["A"], P["C"]),
                                      ("C", ang_c, P["C"], P["A"], P["B"])):
        if abs(value - 90) < 1e-6:
            u1 = ((n1[0] - here[0]), (n1[1] - here[1]))
            u2 = ((n2[0] - here[0]), (n2[1] - here[1]))
            l1, l2 = math.hypot(*u1) or 1, math.hypot(*u2) or 1
            s = min(16, l1 / 3, l2 / 3)
            p1 = (here[0] + u1[0] / l1 * s, here[1] + u1[1] / l1 * s)
            p2 = (here[0] + u2[0] / l2 * s, here[1] + u2[1] / l2 * s)
            p3 = (p1[0] + u2[0] / l2 * s, p1[1] + u2[1] / l2 * s)
            parts.append(f'<polyline fill="none" stroke="{INK}" stroke-width="1.8" points="'
                         f'{fmt(p1[0])},{fmt(p1[1])} {fmt(p3[0])},{fmt(p3[1])} {fmt(p2[0])},{fmt(p2[1])}"/>')
    area = 0.5 * a * b * math.sin(math.radians(ang_c))
    parts.append(_text(width / 2, height - 40, f"∠A = {fmt(ang_a)}°   ∠B = {fmt(ang_b)}°   ∠C = {fmt(ang_c)}°", 13, "middle", MUTED))
    parts.append(_text(width / 2, height - 18, f"Perimeter = {fmt(a + b + c)}{suffix}   Area = {fmt(area)}{suffix + '²' if unit else ''}",
                       13, "middle", MUTED))
    caption = options.get("title") or "Triangle"
    return Diagram(_svg(width, height, parts, caption), width, height, caption)


# -------------------------------------------------------------------- shape
def shape(opts, body):
    options, positional = parse_options(body)
    options = {**opts, **options}
    kind = (positional[0] if positional else options.get("type", "")).lower()
    if kind not in ("rectangle", "square", "ellipse", "polygon"):
        raise DiagramError("Choose a shape: rectangle, square, ellipse or polygon "
                           "(e.g. [shape]rectangle w=6 h=4[/shape]).")
    unit = options.get("unit", "")
    suffix = f" {unit}" if unit else ""
    sq = "²" if unit else ""
    width, height = 420, 310
    title = options.get("title", "")
    parts = [_title(width, title)]
    cx, cy = width / 2, (height - 40) / 2 + (18 if title else 8)
    info_lines = []

    if kind in ("rectangle", "square", "ellipse"):
        if kind == "square":
            w = h = _opt_number(options, ("s", "side", "w"), "side")
            if w is None:
                raise DiagramError("A square needs a side: s=4")
        else:
            w, h = _opt_number(options, ("w", "width"), "w"), _opt_number(options, ("h", "height"), "h")
            if w is None or h is None:
                raise DiagramError(f"A {kind} needs w=… and h=…")
        if w <= 0 or h <= 0:
            raise DiagramError("Sizes must be greater than 0.")
        scale = min(260 / w, 150 / h)
        pw, ph = w * scale, h * scale
        if kind == "ellipse":
            parts.append(f'<ellipse cx="{fmt(cx)}" cy="{fmt(cy)}" rx="{fmt(pw / 2)}" ry="{fmt(ph / 2)}" fill="{TINT}" '
                         f'stroke="{PRIMARY}" stroke-width="3"/>')
            parts.append(_line(cx - pw / 2, cy, cx + pw / 2, cy, PALETTE[3], 2, "6 4"))
            parts.append(_line(cx, cy - ph / 2, cx, cy + ph / 2, PALETTE[3], 2, "6 4"))
            parts.append(_text(cx, cy - 8, f"w = {fmt(w)}{suffix}", 13, "middle", PALETTE[3], "bold"))
            parts.append(_text(cx + 8, cy + ph / 4, f"h = {fmt(h)}{suffix}", 13, "start", PALETTE[3], "bold"))
            a_, b_ = w / 2, h / 2
            perimeter = math.pi * (3 * (a_ + b_) - math.sqrt((3 * a_ + b_) * (a_ + 3 * b_)))
            info_lines = [f"Area = {fmt(math.pi * a_ * b_)}{suffix}{sq}", f"Perimeter ≈ {fmt(perimeter)}{suffix}"]
        else:
            parts.append(f'<rect x="{fmt(cx - pw / 2)}" y="{fmt(cy - ph / 2)}" width="{fmt(pw)}" height="{fmt(ph)}" '
                         f'fill="{TINT}" stroke="{PRIMARY}" stroke-width="3" stroke-linejoin="round"/>')
            parts.append(_text(cx, cy + ph / 2 + 20, (f"s = {fmt(w)}{suffix}" if kind == "square" else f"w = {fmt(w)}{suffix}"),
                               14, "middle", PALETTE[3], "bold"))
            parts.append(_text(cx + pw / 2 + 12, cy + 5, (f"s = {fmt(h)}{suffix}" if kind == "square" else f"h = {fmt(h)}{suffix}"),
                               14, "start", PALETTE[3], "bold"))
            info_lines = [f"Area = {fmt(w * h)}{suffix}{sq}", f"Perimeter = {fmt(2 * (w + h))}{suffix}"]
    else:
        n_raw = _opt_number(options, ("n", "sides"), "n")
        side = _opt_number(options, ("s", "side"), "side")
        if n_raw is None or int(n_raw) != n_raw or not 3 <= n_raw <= 12:
            raise DiagramError("A polygon needs n=3 … 12 (number of sides), e.g. n=6 s=3")
        n = int(n_raw)
        if side is not None and side <= 0:
            raise DiagramError("The side must be greater than 0.")
        radius = 105
        pts = [(cx + radius * math.cos(-math.pi / 2 + 2 * math.pi * k / n),
                cy + radius * math.sin(-math.pi / 2 + 2 * math.pi * k / n)) for k in range(n)]
        poly = " ".join(f"{fmt(x)},{fmt(y)}" for x, y in pts)
        parts.append(f'<polygon points="{poly}" fill="{TINT}" stroke="{PRIMARY}" stroke-width="3" stroke-linejoin="round"/>')
        interior = (n - 2) * 180 / n
        parts.append(_text(cx, cy + 5, f"{n} sides", 14, "middle", MUTED))
        if side is not None:
            mx, my = (pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2
            dx, dy = mx - cx, my - cy
            norm = math.hypot(dx, dy) or 1
            parts.append(_text(mx + dx / norm * 26, my + dy / norm * 20 + 4, f"s = {fmt(side)}{suffix}", 13, "middle", PALETTE[3], "bold"))
            area = n * side ** 2 / (4 * math.tan(math.pi / n))
            info_lines = [f"Area = {fmt(area)}{suffix}{sq}", f"Perimeter = {fmt(n * side)}{suffix}",
                          f"Interior angle = {fmt(interior)}°"]
        else:
            info_lines = [f"Interior angle = {fmt(interior)}°"]
    if _flag(options, "info") or kind == "polygon":
        for index, line in enumerate(info_lines):
            parts.append(_text(width / 2, height - 12 - (len(info_lines) - 1 - index) * 18, line, 13, "middle", MUTED))
    caption = title or kind.capitalize()
    return Diagram(_svg(width, height, parts, caption), width, height, caption)
