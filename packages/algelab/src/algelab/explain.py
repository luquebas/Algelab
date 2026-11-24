"""Explicação dos algoritmos em etapas (texto em pt-BR com LaTeX, na notação das aulas).

Uma ``Stage`` é um trecho do passo a passo com um objetivo só: "monte a matriz",
"escalone", "calcule T(v₁), T(v₂)". Quem exibe mostra o título e o texto, a matriz de
partida e depois os passos da etapa. Os textos usam ``$…$`` para fórmulas.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from algelab.matrix import Matrix
from algelab.steps import Step

Vector = tuple[Fraction, ...]


@dataclass(frozen=True, slots=True)
class Stage:
    """``factors`` só nas etapas de produto: as matrizes ``(A, B)`` de ``A·B``."""

    title: str
    text: str
    start: Matrix
    steps: tuple[Step, ...]
    factors: tuple[Matrix, Matrix] | None = None


def all_steps(stages: Sequence[Stage]) -> tuple[Step, ...]:
    return tuple(s for stage in stages for s in stage.steps)


# ---------- LaTeX ----------


def tex(x: Fraction) -> str:
    """``3``, ``-3``, ``\\frac{3}{2}``, ``-\\frac{3}{2}``."""
    if x.denominator == 1:
        return str(x.numerator)
    sign = "-" if x < 0 else ""
    return f"{sign}\\frac{{{abs(x.numerator)}}}{{{x.denominator}}}"


def vec(v: Sequence[Fraction]) -> str:
    """``(1, -2, \\frac{1}{2})``."""
    return "(" + ", ".join(tex(x) for x in v) + ")"


def name(base: str, i: int) -> str:
    """``v_{1}`` para ``i = 0``."""
    return f"{base}_{{{i + 1}}}"


def combination(coeffs: Sequence[Fraction], names: Sequence[str]) -> str:
    """``-4v_{1} + 7v_{2} - v_{3}``; termos nulos somem; tudo nulo vira ``0``."""
    out = ""
    for c, n in zip(coeffs, names, strict=True):
        if c == 0:
            continue
        mag = abs(c)
        coef = "" if mag == 1 else tex(mag)
        if not out:
            out = ("-" if c < 0 else "") + coef + n
        else:
            out += (" - " if c < 0 else " + ") + coef + n
    return out or "0"


def column_matrix(
    vectors: Sequence[Sequence[Fraction]], aug_cols: Sequence[Sequence[Fraction]] = ()
) -> Matrix:
    """Vetores como colunas; ``aug_cols`` à direita da barra."""
    cols = [*vectors, *aug_cols]
    rows = tuple(tuple(c[i] for c in cols) for i in range(len(cols[0])))
    return Matrix(rows, len(aug_cols))


def check_vectors(vectors: Sequence[Sequence[Fraction]], what: str = "os vetores") -> int:
    """Confere que há ao menos um vetor e que todos têm o mesmo tamanho; devolve n."""
    if not vectors:
        raise ValueError(f"informe {what}")
    n = len(vectors[0])
    if n == 0 or any(len(v) != n for v in vectors):
        raise ValueError(f"{what} precisam ter o mesmo número de coordenadas")
    return n
