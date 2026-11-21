"""Posto de uma matriz (aula 04)."""

from __future__ import annotations

from dataclasses import dataclass

from algelab.gauss import EchelonResult, gauss
from algelab.matrix import Matrix
from algelab.steps import Step


@dataclass(frozen=True, slots=True)
class RankResult:
    rank: int
    echelon: EchelonResult

    @property
    def steps(self) -> tuple[Step, ...]:
        return self.echelon.steps


def rank(m: Matrix) -> RankResult:
    """Número de linhas não nulas de uma forma escalonada de ``m``.

    Numa matriz aumentada conta todas as colunas (é o posto de M = [A | b]).
    """
    echelon = gauss(m)
    return RankResult(len(echelon.pivots), echelon)
