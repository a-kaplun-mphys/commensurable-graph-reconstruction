"""Formulas in the texts of the program, with real subscripts and superscripts.

The texts of the steps and of the record are plain: an index follows ``_`` and an exponent ``^``; if it has several characters, they are letters and
digits without a gap (Φ_vw, A_X^k) or stand in brackets, as in (T^k)_(1,1) and 2^(k+1). The names of the vertices are a letter and a number. ``pieces`` cuts
such a text into parts; the window, the web page and LaTeX show them in their own ways. As in the article, a boundary vertex g1 is shown as γ₁. (V1) is the
name of a condition of Theorem 4 and stays as it is.
"""
import html as _html
import re
import sys

_PARTS = re.compile(r"""
      _\{(?P<sub1>[^{}]*)\} | _\((?P<sub2>[^()]*)\) | (?<=[^\s_(])_(?P<sub3>[A-Za-z0-9γδΓ]+'?)
    | \^\{(?P<sup1>[^{}]*)\} | \^\((?P<sup2>[^()]*)\) | \^(?P<sup3>[−-]?[A-Za-z0-9]+)
    | (?<![A-Za-z0-9_^.])(?P<letter>(?!V)[A-Za-z])(?P<number>\d+(?:\.\d+)?)(?![A-Za-z0-9])
    | (?<![A-Za-z0-9_^.])(?P<layer>[xy])(?P<index>j\.\d|j\b)
    | (?<![A-Za-z0-9_^.])(?P<call>[A-Za-z])(?=\(|[ ][=≤≥<][ ])
    | (?<![A-Za-z_^'’])(?<![A-Za-z]\.)(?P<alone>[A-Za-z]'?)(?![A-Za-z0-9'’])
""", re.X)
_MINUS = re.compile(r"(?<![\w.)\]}γδΓ'-])-(?=\d)")                    # the minus sign of a number: −1/3
_VARIABLE = re.compile(r"(?<![A-Za-z])([A-Za-z])(?=$)")
_LOW = str.maketrans("0123456789", "₀₁₂₃₄₅₆₇₈₉")
_INDEX = tuple("₀₁₂₃₄₅₆₇₈₉")


def console():
    """The texts contain Greek letters: they are written as UTF-8 also where the system uses an old code page (Windows, output into a file)."""
    for stream in (sys.stdout, sys.stderr):
        if (getattr(stream, "encoding", None) or "utf-8").lower().replace("-", "") != "utf8" and hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")


# after “A” or “a” if it is not the word: the operator A, A c(γ), A², A is ..., the vertex a
_NOT_THE_WORD = re.compile(r"$|[,;:.)^_–²³⁴⁵⁶⁷⁸⁹Α-ω]|[ ](?:[=≤≥<>+−·⟨Α-ω]|\d+[ ]=|[A-Za-z][(_^]|(?:is|has|and)[ ])")
_INITIAL = re.compile(r"\.[ \u00a0](?!(?:An?|The|This|There|Then|Its?|In|If|For|So|All|Every|Here|Each)\b)[A-Z]")


def _variable(text, i):
    """Whether the single letter at the place i is a variable. It is not in: a graph, 0.01 s, (b) The edges, S. Avdonin, e.g., C₁₀H₈."""
    c, before, after = text[i], text[max(0, i - 12):i], text[i + 1:i + 24]
    if after[:1] in _INDEX or before[-1:] in _INDEX:
        return c not in "CH"                                     # M₁, K₃,₃; but C₁₀H₈
    if re.search(r"(?:^|\s)\($", before) and re.match(r"\) [A-Z]", after) or c in "sm" and re.search(r"\d[ \u00a0]$", before):
        return False
    if re.match(r"\.[a-z]", after) or c.isupper() and _INITIAL.match(after):
        return False
    return c not in "aA" or bool(_NOT_THE_WORD.match(after) or re.search(r"(?:operator |→ |ν |–|\()$", before))


def pieces(text):
    """[(style, piece)]: "" plain text, "var" a variable (italic), "sub", "sup"."""
    text = _MINUS.sub("−", text)
    out, last = [], 0

    def plain(part, before_index=False):
        """The letter before an index is a variable."""
        found = _VARIABLE.search(part) if before_index else None
        if found:
            if part[:-1]:
                out.append(("", part[:-1]))
            out.append(("var", part[-1]))
        elif part:
            out.append(("", part))

    for m in _PARTS.finditer(text):
        found = m.groupdict()
        kind = m.lastgroup
        if kind == "alone" and not _variable(text, m.start()):
            continue
        plain(text[last:m.start()], kind[:3] in ("sub", "sup"))
        if kind in ("number", "index"):
            letter = found["letter"] or found["layer"]
            out.append(("var", "γ" if letter == "g" else letter))
            out.append(("sub", found["number"] or found["index"]))
        elif kind in ("call", "alone"):
            out.append(("var", found[kind]))
        else:
            out.append((kind[:3], found[kind]))
        last = m.end()
    plain(text[last:])
    return out


def name(v):
    """The name of a vertex in a picture: x12 as x₁₂, g1 as γ₁."""
    v = str(v)
    found = re.fullmatch(r"([A-Za-z])(\d+)('?)", v)
    if not found:
        return v
    return ("γ" if found[1] == "g" else found[1]) + found[2].translate(_LOW) + found[3]


def names(text):
    """Only the names of the vertices are changed, every sign keeps its place: for tables with a fixed width."""
    return re.sub(r"(?<![A-Za-z0-9_^.])([A-Za-z])(\d+)(?![A-Za-z0-9.])", lambda m: ("γ" if m[1] == "g" else m[1]) + m[2].translate(_LOW), _MINUS.sub("−", text))


_NAME = "<i>[^<>]*</i>(?:<sub>[^<>]*</sub>)?"
_TOGETHER = re.compile(r"([|‖])(?:<[^<>]*>|[^\s|‖<>])+\1²?|" + f"{_NAME}–{_NAME}(?::\u00a0[^\\s,;.<]+)?")           # |Ω|, ‖c‖², and an edge x–y: 2


def html(text):
    """The text as HTML; short formulas are not broken at the end of a line."""
    marks = {"": "{}", "var": "<i>{}</i>", "sub": "<sub>{}</sub>", "sup": "<sup>{}</sup>"}
    out = "".join(marks[style].format(html(piece) if style[0:1] == "s" and "_" in piece else _html.escape(piece, quote=False)) for style, piece in pieces(text))
    return _TOGETHER.sub(r'<span class="formula">\g<0></span>', out)


# ---------------------------------------------------------------------- LaTeX
_MATH = {"α": r"\alpha", "β": r"\beta", "γ": r"\gamma", "δ": r"\delta", "ζ": r"\zeta", "η": r"\eta", "ι": r"\iota", "λ": r"\lambda", "μ": r"\mu", "ν": r"\nu",
         "π": r"\pi", "ρ": r"\rho", "σ": r"\sigma", "τ": r"\tau", "φ": r"\varphi", "ψ": r"\psi", "ω": r"\omega", "Γ": r"\Gamma", "Δ": r"\Delta", "Π": r"\Pi",
         "Σ": r"\Sigma", "Φ": r"\Phi", "Ψ": r"\Psi", "Ω": r"\Omega", "ℓ": r"\ell", "ℋ": r"\mathcal H", "ℕ": r"\mathbb N", "‖": r"\|", "⟨": r"\langle ",
         "⟩": r"\rangle ", "≤": r"\leq ", "≥": r"\geq ", "≠": r"\neq ", "≈": r"\approx ", "·": r"\cdot ", "×": r"\times ", "−": "-", "→": r"\to ", "∈": r"\in ",
         "∞": r"\infty", "½": r"\frac12", "°": r"^\circ", "√": r"\surd ", "⊥": r"\perp ", "✓": r"\surd", "✗": r"\times", "|": r"|"}
_LOWERED, _RAISED = dict(zip("₀₁₂₃₄₅₆₇₈₉", "0123456789")), dict(zip("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-"))
_SPECIAL = {"\\": r"\textbackslash{}", "{": r"\{", "}": r"\}", "%": r"\%", "&": r"\&", "#": r"\#", "$": r"\$", "_": r"\_", "^": r"\^{}", "~": r"\~{}",
            "–": "--", "—": "---", "…": r"\dots{}", "“": "``", "”": "''", "’": "'", "é": r"\'e", "ń": r"\'n", "ö": r'\"o', "ü": r'\"u', "\u00a0": "~", "\u202f": r"\,"}


def _tex(text, math=False):
    """Plain text for LaTeX as [(is it a formula, part)]; ``math``: the whole text is a formula."""
    out, k = [], 0
    while k < len(text):
        c = text[k]
        if c == "√" and re.match(r"√\d+", text[k:]):             # √2
            digits = re.match(r"√(\d+)", text[k:])[1]
            out.append((True, r"\sqrt{%s}" % digits))
            k += 1 + len(digits)
            continue
        if c in _LOWERED or c in _RAISED:
            table, end = _LOWERED if c in _LOWERED else _RAISED, k
            while end < len(text) and text[end] in table:
                end += 1
            out.append((True, ("_" if table is _LOWERED else "^") + "{" + "".join(table[e] for e in text[k:end]) + "}"))
            k = end
            continue
        if c in _MATH:
            out.append((True, _MATH[c].strip()))
        elif c == "'" and text[k - 1:k] in ("γ", "Γ"):           # γ'
            out.append((True, c))
        elif math:
            out.append((True, {"–": "-", "…": r"\dots", "’": "'"}.get(c, _SPECIAL.get(c, c))))
        else:
            out.append((False, _SPECIAL.get(c, c if ord(c) < 128 else "?")))
        k += 1
    return out


def _joined(parts):
    """Neighboring formulas become one; a command is separated from a letter behind it."""
    out, inside = [], False
    for math, part in parts:
        if math != inside:
            out.append("$")
            inside = math
        elif math and re.match(r"[A-Za-z]", part) and out and re.search(r"\\[A-Za-z]+$", out[-1]):
            out.append(" ")
        out.append(part)
    return "".join(out) + ("$" if inside else "")


def latex(text):
    """The text for LaTeX, with formulas between dollars."""
    out = []
    for style, piece in pieces(text):
        if style == "":
            out += _tex(piece)
        elif style == "var":
            out += _tex(piece, True)
        else:
            body = latex(piece).replace("$", "") if "_" in piece else _joined(_tex(piece, True)).strip("$")
            out.append((True, ("_" if style == "sub" else "^") + "{" + body + "}"))
    return _joined(out).replace("$--$", r"$\nobreakdash--$")       # the edge x–y stays in one line
