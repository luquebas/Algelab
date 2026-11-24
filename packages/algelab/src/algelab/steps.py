"""Passo do passo a passo: uma operação por passo.

Operações elementares com linhas (aulas 02 e 03): ``swap``, ``scale`` e ``add``.
Produto de matrizes (aulas 06 e 17): ``product`` calcula **uma entrada** do produto
``C = A·B`` por passo, ``c_ij = a_i1·b_1j + … + a_in·b_nj``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Literal, get_args

from algelab.matrix import Matrix, format_fraction, to_fraction

Op = Literal["swap", "scale", "add", "product"]
"""``swap``: Li↔Lj · ``scale``: Li→βLi · ``add``: Li→Li+βLj · ``product``: c_ij de A·B."""

ROW_OPS: tuple[str, ...] = ("swap", "scale", "add")
_OPS: tuple[str, ...] = get_args(Op)


@dataclass(frozen=True, slots=True)
class Step:
    """Uma operação e a matriz depois dela.

    ``rows``, ``pivot`` e ``entry`` são 0-based. Para ``add``, ``rows = (i, j)`` significa
    ``Li → Li + factor·Lj``.

    Para ``product``, ``entry = (i, j)`` é a entrada calculada, ``rows = (i,)``, ``factor``
    é o valor de ``c_ij`` e ``matrix`` é o produto **inteiro**: quem exibe mostra só as
    entradas até ``entry`` (ordem linha a linha), como no cálculo feito à mão.
    """

    op: Op
    rows: tuple[int, ...]
    factor: Fraction | None
    pivot: tuple[int, int] | None
    matrix: Matrix
    note: str
    entry: tuple[int, int] | None = None

    def __post_init__(self) -> None:
        if self.op not in _OPS:
            raise ValueError(f"operação desconhecida: {self.op!r}")
        if self.op == "product":
            if self.entry is None or self.factor is None:
                raise ValueError("'product' precisa da entrada calculada e do seu valor")
            i, j = self.entry
            if not (0 <= i < self.matrix.nrows and 0 <= j < self.matrix.ncols):
                raise ValueError("entrada fora da matriz")
            if self.rows != (i,) or self.matrix[i, j] != self.factor:
                raise ValueError("'product': rows e factor precisam corresponder à entrada")
            return
        if self.entry is not None:
            raise ValueError("só 'product' tem 'entry'")
        if self.op == "scale":
            if len(self.rows) != 1:
                raise ValueError("'scale' usa exatamente uma linha")
            if self.factor is None or self.factor == 0:
                raise ValueError("'scale' precisa de um fator não nulo")
        else:
            if len(self.rows) != 2 or self.rows[0] == self.rows[1]:
                raise ValueError(f"'{self.op}' usa duas linhas distintas")
            if self.op == "swap" and self.factor is not None:
                raise ValueError("'swap' não tem fator")
            if self.op == "add" and self.factor is None:
                raise ValueError("'add' precisa de um fator")
        if any(not 0 <= r < self.matrix.nrows for r in self.rows):
            raise ValueError("índice de linha fora da matriz")

    @property
    def is_row_op(self) -> bool:
        """Operação elementar com linhas (pode ser reaplicada com ``ops.apply``)."""
        return self.op in ROW_OPS

    def to_dict(self) -> dict[str, Any]:
        """Versão serializável em JSON (frações como ``"3/2"``)."""
        return {
            "op": self.op,
            "rows": list(self.rows),
            "factor": None if self.factor is None else format_fraction(self.factor),
            "pivot": None if self.pivot is None else list(self.pivot),
            "entry": None if self.entry is None else list(self.entry),
            "matrix": self.matrix.to_json(),
            "note": self.note,
        }

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Step:
        op = data["op"]
        if op not in _OPS:
            raise ValueError(f"operação desconhecida: {op!r}")
        factor = data.get("factor")
        pivot = data.get("pivot")
        entry = data.get("entry")
        for name, pair in (("pivot", pivot), ("entry", entry)):
            if pair is not None and len(pair) != 2:
                raise ValueError(f"'{name}' precisa ter duas coordenadas")
        return cls(
            op=op,
            rows=tuple(int(r) for r in data["rows"]),
            factor=None if factor is None else to_fraction(factor),
            pivot=None if pivot is None else (int(pivot[0]), int(pivot[1])),
            matrix=Matrix.from_json(data["matrix"]),
            note=str(data.get("note", "")),
            entry=None if entry is None else (int(entry[0]), int(entry[1])),
        )
