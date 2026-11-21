"""Algoritmo 1 da aula 03: redução à forma escalonada (eliminação de Gauss)."""

from __future__ import annotations

from dataclasses import dataclass

from algelab import ops
from algelab.matrix import Matrix
from algelab.steps import Step


@dataclass(frozen=True, slots=True)
class EchelonResult:
    """Matriz final, passos e pivôs ``(linha, coluna)`` (0-based)."""

    original: Matrix
    matrix: Matrix
    steps: tuple[Step, ...]
    pivots: tuple[tuple[int, int], ...]


def _pos(i: int, j: int) -> str:
    return f"({i + 1}, {j + 1})"


def gauss(m: Matrix, *, only_coefficients: bool = False) -> EchelonResult:
    """Escalona ``m`` coluna por coluna, da esquerda para a direita.

    1. Acha a primeira coluna com elemento não nulo (da linha atual para baixo);
    2. se preciso, permuta para trazer a primeira linha não nula para a posição do pivô;
    3. usa o pivô para zerar os elementos abaixo dele com Li → Li + βLj;
    4. repete na submatriz sem a linha do pivô.

    O pivô não é normalizado para 1 (a aula diz que isso é opcional).
    Com ``only_coefficients=True`` só procura pivôs à esquerda da barra (usado na inversa).
    """
    limit = m.ncoef if only_coefficients else m.ncols
    steps: list[Step] = []
    pivots: list[tuple[int, int]] = []
    a = m
    r = 0
    for c in range(limit):
        if r == a.nrows:
            break
        k = next((i for i in range(r, a.nrows) if a[i, c] != 0), None)
        if k is None:
            continue
        pivot = (r, c)
        if k != r:
            step = ops.swap(
                a, r, k, pivot=pivot, purpose=f"traz um elemento não nulo para o pivô {_pos(r, c)}"
            )
            steps.append(step)
            a = step.matrix
        for i in range(r + 1, a.nrows):
            if a[i, c] != 0:
                step = ops.add(
                    a,
                    i,
                    r,
                    -a[i, c] / a[r, c],
                    pivot=pivot,
                    purpose=f"zera o elemento {_pos(i, c)} abaixo do pivô {_pos(r, c)}",
                )
                steps.append(step)
                a = step.matrix
        pivots.append(pivot)
        r += 1
    return EchelonResult(m, a, tuple(steps), tuple(pivots))


def is_echelon(m: Matrix) -> bool:
    """Forma escalonada por linhas (aula 03): linhas nulas embaixo e cada elemento
    principal à direita do da linha anterior."""
    previous = -1
    seen_zero = False
    for i in range(m.nrows):
        lead = m.leading_col(i)
        if lead is None:
            seen_zero = True
            continue
        if seen_zero or lead <= previous:
            return False
        previous = lead
    return True
