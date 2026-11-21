"""Matriz imutável com aritmética exata (``fractions.Fraction``).

Índices são 0-based no código; os textos para o usuário (``Step.note``) usam a
numeração das aulas, a partir de 1 (``L1``, ``L2``...).
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

Scalar = int | Fraction | str
"""Escalar aceito na entrada: inteiro, ``Fraction`` ou texto como ``"3/2"``."""


def to_fraction(value: Scalar) -> Fraction:
    """Converte um escalar de entrada em ``Fraction``. ``float`` é rejeitado."""
    if isinstance(value, bool):
        raise TypeError(f"escalar inválido: {value!r}")
    if isinstance(value, Fraction):
        return value
    if isinstance(value, int):
        return Fraction(value)
    if isinstance(value, str):
        try:
            return Fraction(value.strip())
        except (ValueError, ZeroDivisionError) as exc:
            raise ValueError(f"escalar inválido: {value!r}") from exc
    raise TypeError(f"escalar inválido: {value!r} (use int, Fraction ou texto como '3/2')")


def format_fraction(value: Fraction) -> str:
    """Formata para JSON e notas: ``"3/2"``, ``"-3"``, ``"0"``."""
    return str(value)


@dataclass(frozen=True, slots=True)
class Matrix:
    """Matriz m×n de frações.

    ``aug`` é o número de colunas à direita da barra: 0 para uma matriz comum,
    1 para a matriz aumentada ``[A | b]`` e n para ``[A | I]``.
    """

    rows: tuple[tuple[Fraction, ...], ...]
    aug: int = 0

    def __post_init__(self) -> None:
        if not self.rows or not self.rows[0]:
            raise ValueError("a matriz precisa ter ao menos uma linha e uma coluna")
        n = len(self.rows[0])
        if any(len(row) != n for row in self.rows):
            raise ValueError("todas as linhas precisam ter o mesmo número de colunas")
        if any(not isinstance(x, Fraction) for row in self.rows for x in row):
            raise TypeError("as entradas precisam ser Fraction (use Matrix.from_rows)")
        if not 0 <= self.aug < n:
            raise ValueError(f"aug deve estar entre 0 e {n - 1}, recebeu {self.aug}")

    # ---------- construção ----------

    @classmethod
    def from_rows(cls, rows: Iterable[Iterable[Scalar]], aug: int = 0) -> Matrix:
        return cls(tuple(tuple(to_fraction(x) for x in row) for row in rows), aug)

    @classmethod
    def identity(cls, n: int) -> Matrix:
        if n < 1:
            raise ValueError("a ordem da identidade precisa ser ≥ 1")
        return cls.from_rows([[1 if i == j else 0 for j in range(n)] for i in range(n)])

    @classmethod
    def from_json(cls, data: Mapping[str, Any]) -> Matrix:
        rows = data.get("rows")
        aug = data.get("aug", 0)
        if not isinstance(rows, list) or not all(isinstance(r, list) for r in rows):
            raise ValueError("'rows' precisa ser uma lista de listas")
        if not isinstance(aug, int) or isinstance(aug, bool):
            raise ValueError("'aug' precisa ser um inteiro")
        return cls.from_rows(rows, aug)

    def to_json(self) -> dict[str, Any]:
        return {
            "rows": [[format_fraction(x) for x in row] for row in self.rows],
            "aug": self.aug,
        }

    # ---------- forma ----------

    @property
    def nrows(self) -> int:
        return len(self.rows)

    @property
    def ncols(self) -> int:
        return len(self.rows[0])

    @property
    def ncoef(self) -> int:
        """Número de colunas à esquerda da barra (colunas dos coeficientes)."""
        return self.ncols - self.aug

    def __getitem__(self, key: tuple[int, int]) -> Fraction:
        i, j = key
        return self.rows[i][j]

    def with_rows(self, rows: Iterable[Iterable[Fraction]]) -> Matrix:
        """Nova matriz com as linhas dadas e o mesmo ``aug``."""
        return Matrix(tuple(tuple(row) for row in rows), self.aug)

    def leading_col(self, i: int) -> int | None:
        """Coluna do elemento principal (primeiro não nulo) da linha i, ou None se nula."""
        return next((j for j, x in enumerate(self.rows[i]) if x != 0), None)

    def coefficients(self) -> Matrix:
        """Parte à esquerda da barra (sem ``aug``)."""
        return Matrix(tuple(row[: self.ncoef] for row in self.rows))

    def augmented_part(self) -> Matrix:
        """Parte à direita da barra; erro se a matriz não é aumentada."""
        if self.aug == 0:
            raise ValueError("a matriz não é aumentada")
        return Matrix(tuple(row[self.ncoef :] for row in self.rows))

    def augment(self, other: Matrix) -> Matrix:
        """``[self | other]``; as colunas de ``other`` ficam à direita da barra."""
        if self.aug != 0 or other.aug != 0:
            raise ValueError("só é possível aumentar matrizes comuns")
        if self.nrows != other.nrows:
            raise ValueError("as matrizes precisam ter o mesmo número de linhas")
        return Matrix(tuple(a + b for a, b in zip(self.rows, other.rows, strict=True)), other.ncols)

    # ---------- operações ----------

    def transpose(self) -> Matrix:
        if self.aug != 0:
            raise ValueError("transposta de matriz aumentada não está definida")
        return Matrix(tuple(zip(*self.rows, strict=True)))

    def __matmul__(self, other: Matrix) -> Matrix:
        if self.aug != 0 or other.aug != 0:
            raise ValueError("produto de matriz aumentada não está definido")
        if self.ncols != other.nrows:
            raise ValueError(
                f"dimensões incompatíveis: {self.nrows}×{self.ncols} · {other.nrows}×{other.ncols}"
            )
        cols = tuple(zip(*other.rows, strict=True))

        def dot(row: tuple[Fraction, ...], col: tuple[Fraction, ...]) -> Fraction:
            return sum((a * b for a, b in zip(row, col, strict=True)), Fraction(0))

        return Matrix(tuple(tuple(dot(row, col) for col in cols) for row in self.rows))
