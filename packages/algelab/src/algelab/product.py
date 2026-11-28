"""Produto de matrizes passo a passo (aula 06; matriz da composição, aula 17).

Um passo por entrada, linha a linha: ``c_ij = a_i1·b_1j + a_i2·b_2j + … + a_in·b_nj``
("linha i de A vezes coluna j de B").
"""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction

from algelab.matrix import Matrix, format_fraction
from algelab.steps import Step


@dataclass(frozen=True, slots=True)
class ProductResult:
    left: Matrix
    right: Matrix
    matrix: Matrix
    steps: tuple[Step, ...]


def _factor(x: Fraction) -> str:
    s = format_fraction(x)
    return f"({s})" if x < 0 or x.denominator != 1 else s


def entry_note(a: Matrix, b: Matrix, i: int, j: int, left: str = "A", right: str = "B") -> str:
    """``c21 = 2 × 1 + 5 × 1 = 7 (linha 2 de A vezes coluna 1 de B)``."""
    terms = " + ".join(f"{_factor(a[i, k])} × {_factor(b[k, j])}" for k in range(a.ncols))
    value = sum((a[i, k] * b[k, j] for k in range(a.ncols)), Fraction(0))
    return (
        f"c{i + 1}{j + 1} = {terms} = {format_fraction(value)} "
        f"(linha {i + 1} de {left} vezes coluna {j + 1} de {right})"
    )


def multiply(a: Matrix, b: Matrix, *, left: str = "A", right: str = "B") -> ProductResult:
    """``A·B`` com um passo ``product`` por entrada. ``left``/``right`` nomeiam as
    matrizes nas notas (ex.: ``[S]`` e ``[T]``)."""
    c = a @ b  # valida as dimensões
    steps = tuple(
        Step("product", (i,), c[i, j], None, c, entry_note(a, b, i, j, left, right), (i, j))
        for i in range(c.nrows)
        for j in range(c.ncols)
    )
    return ProductResult(a, b, c, steps)
