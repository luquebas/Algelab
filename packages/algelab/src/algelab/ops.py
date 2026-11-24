"""As três operações elementares com linhas (aulas 02 e 03), como funções puras.

Cada função devolve um ``Step`` com a matriz depois da operação e uma nota em pt-BR
na notação das aulas: ``L2 ↔ L3``, ``L3 → (1/8)L3``, ``L2 → L2 - 2L1``.
"""

from __future__ import annotations

from collections.abc import Iterable
from fractions import Fraction

from algelab.matrix import Matrix, Scalar, format_fraction, to_fraction
from algelab.steps import Op, Step


def _label(i: int) -> str:
    return f"L{i + 1}"


def _coef(beta: Fraction) -> str:
    """Coeficiente antes de uma linha: ``3``, ``(-2)``, ``(1/8)``; vazio para 1."""
    if beta == 1:
        return ""
    if beta.denominator == 1 and beta > 0:
        return format_fraction(beta)
    return f"({format_fraction(beta)})"


def describe(op: Op, rows: tuple[int, ...], factor: Fraction | None) -> str:
    """Texto da operação na notação das aulas."""
    if op == "swap":
        return f"{_label(rows[0])} ↔ {_label(rows[1])}"
    assert factor is not None
    i = rows[0]
    if op == "scale":
        return f"{_label(i)} → {_coef(factor)}{_label(i)}"
    j = rows[1]
    sign = "+" if factor > 0 else "-"
    return f"{_label(i)} → {_label(i)} {sign} {_coef(abs(factor))}{_label(j)}"


def _check_row(m: Matrix, i: int) -> None:
    if not 0 <= i < m.nrows:
        raise ValueError(f"linha {i + 1} não existe numa matriz com {m.nrows} linhas")


def _apply(m: Matrix, op: Op, rows: tuple[int, ...], factor: Fraction | None) -> Matrix:
    for r in rows:
        _check_row(m, r)
    new = [list(row) for row in m.rows]
    if op == "swap":
        i, j = rows
        if i == j:
            raise ValueError("a permutação precisa de duas linhas distintas")
        new[i], new[j] = new[j], new[i]
    elif op == "scale":
        (i,) = rows
        if factor is None or factor == 0:
            raise ValueError("o escalar β precisa ser não nulo")
        new[i] = [factor * x for x in new[i]]
    else:
        i, j = rows
        if i == j:
            raise ValueError("em Li → Li + βLj é preciso i ≠ j")
        assert factor is not None
        new[i] = [a + factor * b for a, b in zip(new[i], new[j], strict=True)]
    return m.with_rows(new)


def _step(
    m: Matrix,
    op: Op,
    rows: tuple[int, ...],
    factor: Fraction | None,
    pivot: tuple[int, int] | None,
    purpose: str,
) -> Step:
    result = _apply(m, op, rows, factor)
    desc = describe(op, rows, factor)
    return Step(op, rows, factor, pivot, result, f"{desc}: {purpose}" if purpose else desc)


def swap(
    m: Matrix, i: int, j: int, *, pivot: tuple[int, int] | None = None, purpose: str = ""
) -> Step:
    """Li ↔ Lj."""
    return _step(m, "swap", (i, j), None, pivot, purpose)


def scale(
    m: Matrix,
    i: int,
    beta: Scalar,
    *,
    pivot: tuple[int, int] | None = None,
    purpose: str = "",
) -> Step:
    """Li → βLi, com β ≠ 0."""
    return _step(m, "scale", (i,), to_fraction(beta), pivot, purpose)


def add(
    m: Matrix,
    i: int,
    j: int,
    beta: Scalar,
    *,
    pivot: tuple[int, int] | None = None,
    purpose: str = "",
) -> Step:
    """Li → Li + βLj, com i ≠ j."""
    return _step(m, "add", (i, j), to_fraction(beta), pivot, purpose)


def apply(m: Matrix, step: Step) -> Matrix:
    """Aplica a operação descrita por ``step`` a ``m`` (ignora ``step.matrix``).

    Só para operações elementares com linhas; um passo ``product`` não é reaplicável."""
    if not step.is_row_op:
        raise ValueError(f"'{step.op}' não é uma operação elementar com linhas")
    return _apply(m, step.op, step.rows, step.factor)


def replay(m: Matrix, steps: Iterable[Step]) -> Matrix:
    """Reaplica os passos a partir de ``m`` e devolve a matriz final."""
    for step in steps:
        m = apply(m, step)
    return m
