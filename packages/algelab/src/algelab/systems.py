"""Classificação (Teorema do Posto, aula 04) e solução paramétrica (aula 03)."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from enum import StrEnum
from fractions import Fraction

from algelab.gauss import EchelonResult, gauss
from algelab.matrix import Matrix, Scalar, to_fraction
from algelab.rref import jordan
from algelab.steps import Step


class SystemKind(StrEnum):
    SPD = "SPD"
    SPI = "SPI"
    SI = "SI"

    @property
    def description(self) -> str:
        return _DESCRIPTIONS[self]


_DESCRIPTIONS = {
    SystemKind.SPD: "sistema possível e determinado (solução única)",
    SystemKind.SPI: "sistema possível e indeterminado (infinitas soluções)",
    SystemKind.SI: "sistema impossível (sem solução)",
}


@dataclass(frozen=True, slots=True)
class SystemClassification:
    """``rank_a`` = p_A, ``rank_m`` = p_M, ``n_free`` = n − p (None se SI)."""

    kind: SystemKind
    rank_a: int
    rank_m: int
    n_vars: int
    n_free: int | None
    echelon: EchelonResult

    @property
    def steps(self) -> tuple[Step, ...]:
        return self.echelon.steps


@dataclass(frozen=True, slots=True)
class ParametricSolution:
    """x = particular + Σ tₖ·directions[k], um parâmetro por variável livre.

    ``pivot_vars`` e ``free_vars`` são índices 0-based das variáveis.
    """

    particular: tuple[Fraction, ...]
    directions: tuple[tuple[Fraction, ...], ...]
    pivot_vars: tuple[int, ...]
    free_vars: tuple[int, ...]

    def evaluate(self, params: Sequence[Scalar]) -> tuple[Fraction, ...]:
        """Solução particular para os valores dados dos parâmetros."""
        if len(params) != len(self.directions):
            raise ValueError(f"são {len(self.directions)} parâmetros, recebeu {len(params)}")
        x = list(self.particular)
        for t, d in zip(params, self.directions, strict=True):
            tf = to_fraction(t)
            x = [xi + tf * di for xi, di in zip(x, d, strict=True)]
        return tuple(x)


@dataclass(frozen=True, slots=True)
class SolveResult:
    classification: SystemClassification
    solution: ParametricSolution | None
    reduced: EchelonResult

    @property
    def steps(self) -> tuple[Step, ...]:
        return self.reduced.steps


def _check_system(m: Matrix) -> None:
    if m.aug != 1:
        raise ValueError("o sistema precisa ser a matriz aumentada [A | b] (aug = 1)")


def _classify(m: Matrix, echelon: EchelonResult) -> SystemClassification:
    n = m.ncoef
    rank_m = len(echelon.pivots)
    rank_a = sum(1 for _, c in echelon.pivots if c < n)
    if rank_a != rank_m:
        return SystemClassification(SystemKind.SI, rank_a, rank_m, n, None, echelon)
    kind = SystemKind.SPD if rank_a == n else SystemKind.SPI
    return SystemClassification(kind, rank_a, rank_m, n, n - rank_a, echelon)


def classify(m: Matrix) -> SystemClassification:
    """Teorema do Posto: SI se p_A ≠ p_M; SPD se p = n; SPI se p < n."""
    _check_system(m)
    return _classify(m, gauss(m))


def solve(m: Matrix) -> SolveResult:
    """Reduz [A | b] à forma escalonada reduzida e escreve a solução paramétrica."""
    _check_system(m)
    echelon = gauss(m)
    classification = _classify(m, echelon)
    reduced = jordan(echelon)
    if classification.kind is SystemKind.SI:
        return SolveResult(classification, None, reduced)

    n = m.ncoef
    r = reduced.matrix
    pivot_of_col = {c: row for row, c in reduced.pivots}
    pivot_vars = tuple(sorted(pivot_of_col))
    free_vars = tuple(j for j in range(n) if j not in pivot_of_col)

    zero = Fraction(0)
    particular = [zero] * n
    for c, row in pivot_of_col.items():
        particular[c] = r[row, n]
    directions = []
    for f in free_vars:
        d = [zero] * n
        d[f] = Fraction(1)
        for c, row in pivot_of_col.items():
            d[c] = -r[row, f]
        directions.append(tuple(d))
    solution = ParametricSolution(tuple(particular), tuple(directions), pivot_vars, free_vars)
    return SolveResult(classification, solution, reduced)
