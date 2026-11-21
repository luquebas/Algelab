"""Passo do passo a passo: uma operação elementar por passo."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import Any, Literal, get_args

from algelab.matrix import Matrix, format_fraction, to_fraction

Op = Literal["swap", "scale", "add"]
"""``swap``: Li↔Lj · ``scale``: Li→βLi · ``add``: Li→Li+βLj."""

_OPS: tuple[str, ...] = get_args(Op)


@dataclass(frozen=True, slots=True)
class Step:
    """Uma operação elementar e a matriz depois dela.

    ``rows`` e ``pivot`` são 0-based. Para ``add``, ``rows = (i, j)`` significa
    ``Li → Li + factor·Lj``.
    """

    op: Op
    rows: tuple[int, ...]
    factor: Fraction | None
    pivot: tuple[int, int] | None
    matrix: Matrix
    note: str

    def __post_init__(self) -> None:
        if self.op not in _OPS:
            raise ValueError(f"operação desconhecida: {self.op!r}")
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

    def to_dict(self) -> dict[str, Any]:
        """Versão serializável em JSON (frações como ``"3/2"``)."""
        return {
            "op": self.op,
            "rows": list(self.rows),
            "factor": None if self.factor is None else format_fraction(self.factor),
            "pivot": None if self.pivot is None else list(self.pivot),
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
        if pivot is not None and len(pivot) != 2:
            raise ValueError("'pivot' precisa ter duas coordenadas")
        return cls(
            op=op,
            rows=tuple(int(r) for r in data["rows"]),
            factor=None if factor is None else to_fraction(factor),
            pivot=None if pivot is None else (int(pivot[0]), int(pivot[1])),
            matrix=Matrix.from_json(data["matrix"]),
            note=str(data.get("note", "")),
        )
