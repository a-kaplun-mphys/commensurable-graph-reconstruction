"""Exact real numbers q0 + q1*sqrt(s1) + ... + qk*sqrt(sk).

The q are rationals (``fractions.Fraction``) and the s are squarefree integers > 1.
Such numbers form a field, and the numbers 1, sqrt(2), sqrt(3), sqrt(5), sqrt(6), ...
are linearly independent over Q. Edge lengths like 1, sqrt(2), sqrt(3) are therefore
rationally independent, which is the generic case of the reconstruction procedure.

A number with no irrational part is returned as a plain ``Fraction``, so rational
inputs behave exactly as before. ``QNumber`` mixes freely with ``int`` and ``Fraction``
in arithmetic and comparisons; signs are decided with 60 significant digits
(exact zero is detected exactly).
"""
from fractions import Fraction
from math import gcd

import mpmath

_CONTEXT = mpmath.MPContext()
_CONTEXT.dps = 60


def _squarefree(n):
    """n = a^2 * b with b squarefree; returns (a, b)."""
    a, b, p = 1, 1, 2
    while p * p <= n:
        while n % (p * p) == 0:
            n //= p * p
            a *= p
        if n % p == 0:
            n //= p
            b *= p
        p += 1
    return a, b * n


def _primes(n):
    out, p = [], 2
    while p * p <= n:
        if n % p == 0:
            out.append(p)
            while n % p == 0:
                n //= p
        p += 1
    if n > 1:
        out.append(n)
    return out


def _terms(x):
    if isinstance(x, QNumber):
        return dict(x.terms)
    if isinstance(x, (int, Fraction)):
        return {1: Fraction(x)} if x else {}
    raise TypeError(f"not an exact number: {x!r}")


def make(terms):
    """Number from {squarefree s: rational coefficient}; Fraction if there is no irrational part."""
    terms = {s: Fraction(c) for s, c in terms.items() if c}
    if all(s == 1 for s in terms):
        return terms.get(1, Fraction(0))
    return QNumber(tuple(sorted(terms.items())))


def sqrt(n):
    """Exact square root of a positive rational whose numerator and denominator are integers."""
    n = Fraction(n)
    if n < 0:
        raise ValueError("negative number under the square root")
    if n == 0:
        return Fraction(0)
    # sqrt(p/q) = sqrt(p q) / q
    a, b = _squarefree(n.numerator * n.denominator)
    return make({b: Fraction(a, n.denominator)})


def is_exact(x):
    return isinstance(x, (int, Fraction, QNumber))


_ROOTS = {}


def _root(s):
    """float sqrt(s), cached."""
    value = _ROOTS.get(s)
    if value is None:
        value = _ROOTS[s] = float(_CONTEXT.sqrt(s))
    return value


class QNumber:
    __slots__ = ("terms", "_value", "_hash")

    def __init__(self, terms):
        self.terms = terms          # sorted tuple of (s, Fraction), some s > 1
        self._value = None
        self._hash = None

    # ---------------------------------------------------------------- arithmetic
    def __add__(self, other):
        try:
            b = _terms(other)
        except TypeError:
            return NotImplemented
        a = dict(self.terms)
        for s, c in b.items():
            a[s] = a.get(s, 0) + c
        return make(a)

    __radd__ = __add__

    def __neg__(self):
        return QNumber(tuple((s, -c) for s, c in self.terms))

    def __pos__(self):
        return self

    def __sub__(self, other):
        if not is_exact(other):
            return NotImplemented
        return self + (-other)

    def __rsub__(self, other):
        if not is_exact(other):
            return NotImplemented
        return (-self) + other

    def __mul__(self, other):
        if isinstance(other, (int, Fraction)):
            return make({s: c * other for s, c in self.terms})
        if not isinstance(other, QNumber):
            return NotImplemented
        out = {}
        for s1, c1 in self.terms:
            for s2, c2 in other.terms:
                g = gcd(s1, s2)
                s = (s1 // g) * (s2 // g)
                out[s] = out.get(s, 0) + c1 * c2 * g
        return make(out)

    __rmul__ = __mul__

    def _conjugate(self, p):
        return QNumber(tuple((s, -c if s % p == 0 else c) for s, c in self.terms))

    def inverse(self):
        primes = sorted({p for s, _ in self.terms for p in _primes(s)})
        numerator, current = Fraction(1), self
        for p in primes:
            if not isinstance(current, QNumber):
                break
            conjugate = current._conjugate(p)
            numerator = numerator * conjugate
            current = current * conjugate
        return numerator / current

    def __truediv__(self, other):
        if isinstance(other, (int, Fraction)):
            return make({s: c / other for s, c in self.terms})
        if isinstance(other, QNumber):
            return self * other.inverse()
        return NotImplemented

    def __rtruediv__(self, other):
        if isinstance(other, (int, Fraction)):
            return self.inverse() * other
        return NotImplemented

    # ---------------------------------------------------------------- comparison
    @property
    def value(self):
        if self._value is None:
            ctx = _CONTEXT
            self._value = ctx.fsum(ctx.mpf(c.numerator) / c.denominator * ctx.sqrt(s) for s, c in self.terms)
        return self._value

    def _sign_of_difference(self, other):
        d = self - other
        if isinstance(d, QNumber):
            estimate, scale = 0.0, 0.0          # double precision first, 60 digits if close
            for s, c in d.terms:
                v = float(c) * _root(s)
                estimate += v
                scale += abs(v)
            if abs(estimate) > 1e-9 * scale:
                return 1 if estimate > 0 else -1
            return 1 if d.value > 0 else -1
        return (d > 0) - (d < 0)

    def __eq__(self, other):
        if isinstance(other, QNumber):
            return self.terms == other.terms
        if isinstance(other, (int, Fraction)):
            return False
        return NotImplemented

    def __ne__(self, other):
        result = self.__eq__(other)
        return result if result is NotImplemented else not result

    def __lt__(self, other):
        if not is_exact(other):
            return float(self) < other
        return self._sign_of_difference(other) < 0

    def __le__(self, other):
        if not is_exact(other):
            return float(self) <= other
        return self._sign_of_difference(other) <= 0

    def __gt__(self, other):
        if not is_exact(other):
            return float(self) > other
        return self._sign_of_difference(other) > 0

    def __ge__(self, other):
        if not is_exact(other):
            return float(self) >= other
        return self._sign_of_difference(other) >= 0

    def __hash__(self):
        if self._hash is None:
            self._hash = hash(self.terms)
        return self._hash

    def __bool__(self):
        return True

    def __abs__(self):
        return -self if self.value < 0 else self

    def __float__(self):
        return float(self.value)

    def __int__(self):
        return int(self.value)

    # ---------------------------------------------------------------- text
    def __str__(self):
        parts = []
        for s, c in self.terms:
            if s == 1:
                parts.append(("-" if c < 0 else "+", str(abs(c))))
                continue
            mag = abs(c)
            root = f"√{s}"
            if mag == 1:
                text = root
            elif mag.denominator == 1:
                text = f"{mag.numerator}{root}"
            elif mag.numerator == 1:
                text = f"{root}/{mag.denominator}"
            else:
                text = f"{mag.numerator}{root}/{mag.denominator}"
            parts.append(("-" if c < 0 else "+", text))
        out = parts[0][1] if parts[0][0] == "+" else "-" + parts[0][1]
        for sign, text in parts[1:]:
            out += sign + text
        return out

    def __repr__(self):
        return f"QNumber({self})"

    def tex(self, latex=False):
        frac = r"\tfrac" if latex else r"\frac"
        parts = []
        for s, c in self.terms:
            mag = abs(c)
            root = "" if s == 1 else rf"\sqrt{{{s}}}"
            if mag.denominator == 1:
                text = (str(mag.numerator) if (s == 1 or mag.numerator != 1) else "") + root
            else:
                top = str(mag.numerator) if (s == 1 or mag.numerator != 1) else ""
                text = f"{frac}{{{top}{root}}}{{{mag.denominator}}}" if top or root else f"{frac}{{1}}{{{mag.denominator}}}"
            parts.append(("-" if c < 0 else "+", text))
        out = parts[0][1] if parts[0][0] == "+" else "-" + parts[0][1]
        for sign, text in parts[1:]:
            out += sign + text
        return out


def parse_number(text):
    """Exact number from text: 2, 3.3, 57/10, sqrt(2), 1+sqrt(3)/2, 2√5 ..."""
    text = str(text).strip().replace(",", ".")
    if not text:
        raise ValueError("empty number")
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError):
        pass
    import re
    import sympy
    from sympy.parsing.sympy_parser import (implicit_multiplication_application, parse_expr,
                                            rationalize, standard_transformations)
    source = re.sub(r"√\s*(\d+)", r" sqrt(\1)", text).replace("√", " sqrt")
    try:
        expr = sympy.expand(parse_expr(source, transformations=standard_transformations
                                       + (implicit_multiplication_application, rationalize)))
    except Exception as exc:
        raise ValueError(f"cannot read the number '{text}'") from exc
    terms = {}
    for term, coefficient in expr.as_coefficients_dict().items():
        if not coefficient.is_Rational:
            raise ValueError(f"cannot read the number '{text}'")
        c = Fraction(int(coefficient.p), int(coefficient.q))
        if term == 1:
            s, factor = 1, 1
        elif term.is_Pow and term.exp == sympy.Rational(1, 2) and term.base.is_Integer and term.base > 0:
            factor, s = _squarefree(int(term.base))
        else:
            raise ValueError(f"'{text}' is not a rational combination of square roots")
        terms[s] = terms.get(s, 0) + c * factor
    return make(terms)


def text_of(x):
    """Short text of an exact number."""
    return str(x)


def tex_of(x, latex=False):
    if isinstance(x, QNumber):
        return x.tex(latex)
    x = Fraction(x)
    if x.denominator == 1:
        return str(x.numerator)
    frac = r"\tfrac" if latex else r"\frac"
    sign = "-" if x < 0 else ""
    return f"{sign}{frac}{{{abs(x.numerator)}}}{{{x.denominator}}}"


def rational_coordinates(x):
    """Coordinates of x in the basis (1, sqrt 2, sqrt 3, sqrt 5, ...): {s: Fraction}."""
    return _terms(x)
