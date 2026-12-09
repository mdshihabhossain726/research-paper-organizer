"""Math shortcode formatter (pure Python, no GUI).

Turns a simple typed formula into HTML (for the preview / PDF) or into plain
Unicode text (for Word):

    E = mc^2            ->  E = mc²
    a/b + c/d           ->  two stacked fractions
    (a+b)/(c+d)         ->  one stacked fraction
    sqrt(x^2 + y^2)     ->  √ with a bar over the content
    sum_(i=1)^n x_i     ->  ∑ with sub/superscripts
    alpha, beta, pi, theta, Delta, inf, <=, >=, !=, +-, ->, *, deg ...

`math_html(expr)` and `math_plain(expr)` never raise: odd input is shown as typed.
"""
import html as html_lib
import re

GREEK = {
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "zeta": "ζ",
    "eta": "η", "theta": "θ", "iota": "ι", "kappa": "κ", "lambda": "λ", "mu": "μ",
    "nu": "ν", "xi": "ξ", "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ",
    "upsilon": "υ", "phi": "φ", "chi": "χ", "psi": "ψ", "omega": "ω",
    "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ", "Xi": "Ξ", "Pi": "Π",
    "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
}
SYMBOLS = {
    "sum": "∑", "prod": "∏", "int": "∫", "inf": "∞", "infinity": "∞", "approx": "≈",
    "cdot": "·", "times": "×", "deg": "°", "partial": "∂", "nabla": "∇", "pm": "±",
    "neq": "≠", "leq": "≤", "geq": "≥", "to": "→", "in": "∈", "forall": "∀", "exists": "∃",
}
WORDS = {**GREEK, **SYMBOLS}

SUPERSCRIPT = str.maketrans("0123456789+-−=()ni", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻⁼⁽⁾ⁿⁱ")
SUBSCRIPT = str.maketrans("0123456789+-−=()aehijklmnoprstuvx", "₀₁₂₃₄₅₆₇₈₉₊₋₋₌₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓ")
_SUPER_OK = set("0123456789+-−=()ni")
_SUB_OK = set("0123456789+-−=()aehijklmnoprstuvx")

_SPLIT_OPS = set("+-=<>±≤≥≠≈,→")
_SPACED_OPS = set("+=<>±≤≥≠≈→")


# ------------------------------------------------------------------ parsing
def _match(s, i):
    """Index of the ')' matching the '(' at s[i] (len(s)-1 if unbalanced)."""
    depth = 0
    for j in range(i, len(s)):
        if s[j] == "(":
            depth += 1
        elif s[j] == ")":
            depth -= 1
            if depth == 0:
                return j
    return len(s) - 1


def _split_top(s, separators, keep=False):
    """Split at top level (outside parentheses). A sign right after ^ or _ stays in the term."""
    parts, buf, depth, i = [], "", 0, 0
    while i < len(s):
        ch = s[i]
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if depth == 0 and ch in separators:
            prev = buf[-1:] if buf else ""
            if ch in "+-" and prev in ("^", "_"):
                buf += ch
            else:
                parts.append(buf)
                if keep:
                    parts.append(ch)
                buf = ""
        else:
            buf += ch
        i += 1
    parts.append(buf)
    return parts


def _strip_outer_parens(s):
    s = s.strip()
    if s.startswith("(") and s.endswith(")") and _match(s, 0) == len(s) - 1:
        return s[1:-1]
    return s


def _script_operand(s, i):
    """Parse the operand after ^ or _ starting at s[i]. Returns (nodes, next_index)."""
    n = len(s)
    if i >= n:
        return [("t", "")], i
    if s[i] == "(":
        j = _match(s, i)
        return _parse_seq(s[i + 1:j]), j + 1
    m = re.match(r"[+-]?(\d+(\.\d+)?|[A-Za-z]+)", s[i:])
    if not m:
        return [("t", s[i])], i + 1
    token = m.group(0)
    sign = ""
    if token[0] in "+-":
        sign, token = ("−" if token[0] == "-" else "+"), token[1:]
    if token.isalpha():
        if token in WORDS:
            return [("t", sign + WORDS[token])], i + m.end()
        # x^n : only the first letter is the exponent
        return [("t", sign + token[0])], i + len(m.group(0)) - len(token) + 1
    return [("t", sign + token)], i + m.end()


def _parse_chain(s):
    """Atoms of one term (no top-level + - = / ): letters, numbers, groups, scripts."""
    nodes, i, n = [], 0, len(s)
    while i < n:
        ch = s[i]
        if ch.isspace():
            i += 1
            continue
        if ch == "(":
            j = _match(s, i)
            base = ("seq", [("t", "(")] + _parse_seq(s[i + 1:j]) + [("t", ")")])
            i = j + 1
        elif ch.isascii() and ch.isalpha():
            word = re.match(r"[A-Za-z]+", s[i:]).group(0)
            if word == "sqrt" and s[i + 4:i + 5] == "(":
                j = _match(s, i + 4)
                base = ("sqrt", _parse_seq(s[i + 5:j]))
                i = j + 1
            elif word in WORDS:
                base = ("t", WORDS[word])
                i += len(word)
            else:
                if len(word) > 1:               # "mc": the script belongs to the last letter
                    nodes.append(("t", word[:-1]))
                base = ("t", word[-1])
                i += len(word)
        elif ch.isdigit():
            number = re.match(r"\d+(\.\d+)?", s[i:]).group(0)
            base = ("t", number)
            i += len(number)
        else:
            base = ("t", {"*": "·", "-": "−"}.get(ch, ch))
            i += 1
        sub = sup = None
        while i < n and s[i] in "^_":
            kind = s[i]
            operand, i = _script_operand(s, i + 1)
            if kind == "^":
                sup = operand
            else:
                sub = operand
        nodes.append(("scr", base, sub, sup) if (sub or sup) else base)
    return nodes


def _parse_term(term):
    factors = _split_top(term, "/")
    if len(factors) == 1:
        return _parse_chain(term)
    node = ("frac", _parse_chain(_strip_outer_parens(factors[0])), _parse_chain(_strip_outer_parens(factors[1])))
    for extra in factors[2:]:
        node = ("frac", [node], _parse_chain(_strip_outer_parens(extra)))
    return [node]


def _parse_seq(s):
    nodes = []
    pieces = _split_top(s, _SPLIT_OPS, keep=True)
    for piece in pieces:
        if len(piece) == 1 and piece in _SPLIT_OPS:
            nodes.append(("op", piece))
        elif piece.strip():
            nodes.extend(_parse_term(piece))
    return nodes


# ---------------------------------------------------------------- rendering
def _op_text(op):
    return {"-": "−", ",": ","}.get(op, op)


def _to_html(nodes):
    out = []
    for node in nodes:
        kind = node[0]
        if kind == "t":
            out.append(html_lib.escape(node[1]))
        elif kind == "seq":
            out.append(_to_html(node[1]))
        elif kind == "op":
            op = _op_text(node[1])
            out.append(f" {html_lib.escape(op)} " if node[1] in _SPACED_OPS or node[1] == "-" else
                       (", " if node[1] == "," else html_lib.escape(op)))
        elif kind == "scr":
            _k, base, sub, sup = node
            out.append(_to_html([base]))
            if sub:
                out.append(f"<sub>{_to_html(sub)}</sub>")
            if sup:
                out.append(f"<sup>{_to_html(sup)}</sup>")
        elif kind == "frac":
            out.append(f'<span class="mf"><span class="mf-n">{_to_html(node[1])}</span>'
                       f'<span class="mf-d">{_to_html(node[2])}</span></span>')
        elif kind == "sqrt":
            out.append(f'<span class="msqrt">√<span class="msqrt-b">{_to_html(node[1])}</span></span>')
    return "".join(out)


def _script_plain(nodes, table, allowed, marker):
    text = _to_plain(nodes).replace(" ", "")
    if text and all(ch in allowed for ch in text):
        return text.translate(table)
    return f"{marker}({text})" if len(text) > 1 else f"{marker}{text}"


def _to_plain(nodes):
    out = []
    for node in nodes:
        kind = node[0]
        if kind == "t":
            out.append(node[1])
        elif kind == "seq":
            out.append(_to_plain(node[1]))
        elif kind == "op":
            op = _op_text(node[1])
            out.append(f" {op} " if node[1] in _SPACED_OPS or node[1] == "-" else (", " if node[1] == "," else op))
        elif kind == "scr":
            _k, base, sub, sup = node
            out.append(_to_plain([base]))
            if sub:
                out.append(_script_plain(sub, SUBSCRIPT, _SUB_OK, "_"))
            if sup:
                out.append(_script_plain(sup, SUPERSCRIPT, _SUPER_OK, "^"))
        elif kind == "frac":
            num, den = _to_plain(node[1]), _to_plain(node[2])
            wrap = lambda t: t if re.fullmatch(r"[\w.]+", t) else f"({t})"
            out.append(f"{wrap(num)} / {wrap(den)}")
        elif kind == "sqrt":
            inner = _to_plain(node[1])
            out.append(f"√{inner}" if re.fullmatch(r"[\w.]", inner) else f"√({inner})")
    return "".join(out)


def _prepare(expr):
    expr = (expr or "").strip()
    for old, new in (("<=", "≤"), (">=", "≥"), ("!=", "≠"), ("->", "→"), ("+-", "±")):
        expr = expr.replace(old, new)
    return expr


def math_html(expr):
    """HTML for the preview / PDF (stacked fractions, sub/superscripts, root bar)."""
    try:
        return _to_html(_parse_seq(_prepare(expr)))
    except Exception:  # never break a note because of a formula
        return html_lib.escape(expr or "")


def math_plain(expr):
    """Plain Unicode text for Word documents, e.g. 'E = mc²', '(a + b) / (c + d)'."""
    try:
        return _to_plain(_parse_seq(_prepare(expr)))
    except Exception:
        return expr or ""
