"""Algoritmo de inversão da aula 06: escalonar [A | I] até [I | A⁻¹]."""

from __future__ import annotations

from dataclasses import dataclass

from algelab.gauss import gauss
from algelab.matrix import Matrix
from algelab.rref import jordan
from algelab.steps import Step


@dataclass(frozen=True, slots=True)
class InverseResult:
    """``inverse`` é None quando surge linha nula na parte esquerda."""

    inverse: Matrix | None
    augmented: Matrix
    steps: tuple[Step, ...]

    @property
    def invertible(self) -> bool:
        return self.inverse is not None


def inverse(a: Matrix) -> InverseResult:
    """1. Forma M = [A | I]; 2. escalona M; 3. se surgir linha nula à esquerda,
    A não tem inversa; senão continua até [I | B]; 4. B = A⁻¹."""
    if a.aug != 0:
        raise ValueError("a inversa é de uma matriz comum, não aumentada")
    if a.nrows != a.ncols:
        raise ValueError("só matrizes quadradas podem ter inversa")
    n = a.nrows
    m = a.augment(Matrix.identity(n))
    echelon = gauss(m, only_coefficients=True)
    if len(echelon.pivots) < n:
        return InverseResult(None, echelon.matrix, echelon.steps)
    reduced = jordan(echelon)
    return InverseResult(reduced.matrix.augmented_part(), reduced.matrix, reduced.steps)
