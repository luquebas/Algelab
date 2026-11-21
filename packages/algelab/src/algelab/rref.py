"""Algoritmo 2 da aula 03: forma escalonada reduzida por linhas (Gauss-Jordan)."""

from __future__ import annotations

from algelab import ops
from algelab.gauss import EchelonResult, gauss, is_echelon
from algelab.matrix import Matrix
from algelab.steps import Step


def _pos(i: int, j: int) -> str:
    return f"({i + 1}, {j + 1})"


def jordan(echelon: EchelonResult) -> EchelonResult:
    """Continua um escalonamento até a forma reduzida.

    Da última linha não nula para cima: torna o pivô 1 com Li → βLi e o usa para
    zerar os elementos acima dele. Os passos devolvidos incluem os do escalonamento.
    """
    steps: list[Step] = list(echelon.steps)
    a = echelon.matrix
    for r, c in reversed(echelon.pivots):
        pivot = (r, c)
        if a[r, c] != 1:
            step = ops.scale(
                a, r, 1 / a[r, c], pivot=pivot, purpose=f"torna o pivô {_pos(r, c)} igual a 1"
            )
            steps.append(step)
            a = step.matrix
        for i in range(r):
            if a[i, c] != 0:
                step = ops.add(
                    a,
                    i,
                    r,
                    -a[i, c],
                    pivot=pivot,
                    purpose=f"zera o elemento {_pos(i, c)} acima do pivô {_pos(r, c)}",
                )
                steps.append(step)
                a = step.matrix
    return EchelonResult(echelon.original, a, tuple(steps), echelon.pivots)


def rref(m: Matrix, *, only_coefficients: bool = False) -> EchelonResult:
    """Gauss seguido de Gauss-Jordan. A forma reduzida é única."""
    return jordan(gauss(m, only_coefficients=only_coefficients))


def is_rref(m: Matrix) -> bool:
    """Escalonada, com cada elemento principal igual a 1 e único não nulo na coluna."""
    if not is_echelon(m):
        return False
    for i in range(m.nrows):
        c = m.leading_col(i)
        if c is None:
            continue
        if m[i, c] != 1 or any(m[k, c] != 0 for k in range(m.nrows) if k != i):
            return False
    return True
