"""Gabarito de um exercício computável, calculado com ``algelab``.

É a única fonte do gabarito: o importador das listas e o gerador usam esta função, e o
formato bate com o que ``grading.grade`` espera em cada ``op``.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

from algelab import Matrix, format_fraction, gauss, inverse, rank, rref, solve
from app.services.grading_spaces import SPACE_OPS, space_answer_key


def answer_key(enunciado: Mapping[str, Any]) -> dict[str, Any]:
    op = enunciado["op"]
    if op in SPACE_OPS:
        return space_answer_key(enunciado)
    m = Matrix.from_json(enunciado["matrix"])
    if op == "rref":
        r = rank(m).rank
        return {"matrix": rref(m).matrix.to_json(), "rank": r, "nullity": m.ncoef - r}
    if op == "escalonamento":
        return {"matrix": gauss(m).matrix.to_json()}
    if op == "posto":
        return {"rank": rank(m).rank}
    if op in ("classificacao", "solucao"):
        result = solve(m)
        key: dict[str, Any] = {"kind": result.classification.kind.value}
        sol = result.solution
        if op == "solucao" and sol is not None:
            key["particular"] = [format_fraction(x) for x in sol.particular]
            key["directions"] = [[format_fraction(x) for x in d] for d in sol.directions]
        return key
    if op == "inversa":
        inv = inverse(m).inverse
        return {"invertible": inv is not None, "inverse": None if inv is None else inv.to_json()}
    raise ValueError(f"op sem gabarito: {op!r}")
