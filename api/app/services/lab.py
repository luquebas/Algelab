"""Laboratório: roda um algoritmo do ``algelab`` e devolve o resultado com os passos.

As chaves são os valores do campo ``algoritmo`` de ``content/concepts.yaml``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from algelab import EchelonResult, Matrix, Step, gauss, inverse, rank, rref
from app.services.matrices import InputError


def _steps(steps: tuple[Step, ...]) -> list[dict[str, Any]]:
    return [s.to_dict() for s in steps]


def _echelon(result: EchelonResult) -> dict[str, Any]:
    return {
        "matrix": result.matrix.to_json(),
        "pivots": [list(p) for p in result.pivots],
        "steps": _steps(result.steps),
    }


def _escalonamento(m: Matrix) -> dict[str, Any]:
    return _echelon(gauss(m))


def _rref(m: Matrix) -> dict[str, Any]:
    return _echelon(rref(m))


def _posto(m: Matrix) -> dict[str, Any]:
    result = rank(m)
    return {"rank": result.rank, **_echelon(result.echelon)}


def _inversa(m: Matrix) -> dict[str, Any]:
    try:
        result = inverse(m)
    except ValueError as exc:
        raise InputError(str(exc)) from exc
    return {
        "invertible": result.invertible,
        "inverse": None if result.inverse is None else result.inverse.to_json(),
        "matrix": result.augmented.to_json(),
        "steps": _steps(result.steps),
    }


ALGORITHMS: dict[str, Callable[[Matrix], dict[str, Any]]] = {
    "escalonamento": _escalonamento,
    "rref": _rref,
    "posto": _posto,
    "inversa-gauss-jordan": _inversa,
}


def run_lab(algoritmo: str, m: Matrix) -> dict[str, Any]:
    """Executa ``algoritmo``; ``KeyError`` se ele não existe ou ainda não foi implementado."""
    return {"algoritmo": algoritmo, "input": m.to_json(), **ALGORITHMS[algoritmo](m)}
