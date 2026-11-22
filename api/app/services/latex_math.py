"""Leitura de matrizes e sistemas lineares escritos em LaTeX nas listas do vault.

Só reconhece o que é numérico e linear: um parâmetro (``kz``, ``mx``, ``a^2``), uma
incógnita no denominador (``\\dfrac{2}{u}``) ou um termo independente literal (``= a``)
fazem a função devolver ``None``. Nesses casos a questão não tem gabarito calculável e
entra como aberta.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from fractions import Fraction

from algelab import Matrix

_ENV = r"\\begin\{(?P<env>%s)\}(?P<body>.*?)\\end\{(?P=env)\}"
_MATRIX_RE = re.compile(_ENV % "pmatrix|bmatrix|matrix|vmatrix", re.DOTALL)
_CASES_RE = re.compile(_ENV % "cases", re.DOTALL)
# Separador de linha do LaTeX: \\ seguido opcionalmente de um espaçamento como [2mm].
_ROW_SEP = re.compile(r"\\\\(?:\s*\[[^\]]*\])?")
_FRAC = re.compile(r"^\\[dt]?frac\s*\{\s*(\d+)\s*\}\s*\{\s*(\d+)\s*\}$|^\\[dt]?frac(\d)(\d)$")
_NUMBER = re.compile(r"^\d+(?:[.,]\d+)?$")
# Termo linear: coeficiente opcional e uma incógnita (x, y, x_1, x_{12}).
_TERM = re.compile(
    r"^(?P<coef>(?:\\[dt]?frac\s*\{\s*\d+\s*\}\s*\{\s*\d+\s*\}|\d+(?:[.,]\d+)?)?)\s*"
    r"(?P<var>[a-zA-Z](?:_\{?\d+\}?)?)$"
)
_SPACING = re.compile(r"\\[,;:! ]|\\quad|\\qquad|~")


class NotNumeric(ValueError):
    """O texto não é um número (ou um termo linear) que dê para calcular."""


def _clean(s: str) -> str:
    return _SPACING.sub(" ", s).replace("−", "-").strip()


def parse_number(text: str) -> Fraction:
    """``3``, ``-2``, ``0,5``, ``\\tfrac{1}{2}``, ``-\\dfrac{3}{4}`` → ``Fraction``."""
    s = _clean(text).replace(" ", "")
    sign = 1
    while s[:1] in "+-" and s:
        if s[0] == "-":
            sign = -sign
        s = s[1:]
    if _NUMBER.match(s):
        return sign * Fraction(s.replace(",", "."))
    m = _FRAC.match(s)
    if m:
        num, den = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
        if int(den) == 0:
            raise NotNumeric(f"denominador zero em {text!r}")
        return sign * Fraction(int(num), int(den))
    raise NotNumeric(f"não é um número: {text!r}")


def _rows(body: str) -> list[str]:
    return [r for r in (_clean(x) for x in _ROW_SEP.split(body)) if r]


def find_matrices(latex: str) -> list[Matrix]:
    """Todas as matrizes numéricas do trecho, na ordem. Ignora as que têm letras."""
    out: list[Matrix] = []
    for m in _MATRIX_RE.finditer(latex):
        try:
            rows = [tuple(parse_number(x) for x in r.split("&")) for r in _rows(m.group("body"))]
        except NotNumeric:
            continue
        if rows and all(len(r) == len(rows[0]) for r in rows):
            out.append(Matrix(tuple(rows)))
    return out


@dataclass(frozen=True)
class LinearSystem:
    variables: tuple[str, ...]
    matrix: Matrix  # aumentada [A | b], aug = 1


def _split_terms(expr: str) -> list[str]:
    """``x - 3y + z`` → ``["x", "-3y", "+z"]`` (sinais ficam no termo)."""
    expr = expr.replace(" ", "")
    if not expr:
        raise NotNumeric("lado vazio")
    terms, start, depth = [], 0, 0
    for i, ch in enumerate(expr):
        depth += ch in "{(" or -(ch in "})")
        if ch in "+-" and i > start and depth == 0:
            terms.append(expr[start:i])
            start = i
    terms.append(expr[start:])
    return terms


def _parse_term(term: str) -> tuple[str, Fraction]:
    sign = -1 if term.startswith("-") else 1
    body = term.lstrip("+-")
    m = _TERM.match(body)
    if not m:
        raise NotNumeric(f"termo não linear ou com parâmetro: {term!r}")
    coef = parse_number(m.group("coef")) if m.group("coef") else Fraction(1)
    var = re.sub(r"[{}]", "", m.group("var"))
    return var, sign * coef


# Ordem usual das incógnitas; x_1, x_2… vêm antes, pelo índice.
_CANONICAL = ("x", "y", "z", "w", "t", "u", "v")


def _variable_key(name: str, first_seen: int) -> tuple[int, int]:
    m = re.fullmatch(r"x_(\d+)", name)
    if m:
        return (0, int(m.group(1)))
    if name in _CANONICAL:
        return (1, _CANONICAL.index(name))
    return (2, first_seen)


def parse_cases(latex: str) -> LinearSystem | None:
    """O primeiro ``\\begin{cases}`` do trecho como sistema [A | b], ou ``None``.

    Incógnitas na ordem usual (x, y, z, w, t…; x_1, x_2… pelo índice), mesmo que a
    primeira equação não tenha x; letras fora dessa lista seguem a ordem de aparição.
    """
    m = _CASES_RE.search(latex)
    if not m:
        return None
    try:
        equations: list[tuple[dict[str, Fraction], Fraction]] = []
        order: list[str] = []
        for row in _rows(m.group("body")):
            if row.count("=") != 1:
                return None
            lhs, rhs = row.split("=")
            coefs: dict[str, Fraction] = {}
            for term in _split_terms(lhs):
                var, c = _parse_term(term)
                coefs[var] = coefs.get(var, Fraction(0)) + c
                if var not in order:
                    order.append(var)
            equations.append((coefs, parse_number(rhs)))
    except NotNumeric:
        return None
    if not equations:
        return None
    order = sorted(order, key=lambda v: _variable_key(v, order.index(v)))
    rows = tuple((*(coefs.get(v, Fraction(0)) for v in order), b) for coefs, b in equations)
    return LinearSystem(tuple(order), Matrix(rows, 1))
