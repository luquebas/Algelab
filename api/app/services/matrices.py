"""Conversão de JSON para ``algelab.Matrix`` com limites (entrada vem de usuários)."""

from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction
from typing import Any

from algelab import Matrix, to_fraction

MAX_DIM = 10
MAX_ENTRY_CHARS = 24


class InputError(ValueError):
    """Entrada do usuário inválida; vira HTTP 422 com a mensagem em pt-BR."""


def parse_scalar(value: Any) -> Fraction:
    if isinstance(value, bool) or not isinstance(value, int | str):
        raise InputError(f"escalar inválido: {value!r} (use inteiro ou texto como '3/2')")
    if len(str(value)) > MAX_ENTRY_CHARS:
        raise InputError(f"escalar muito longo (máximo {MAX_ENTRY_CHARS} caracteres)")
    try:
        return to_fraction(value)
    except (TypeError, ValueError) as exc:
        raise InputError(str(exc)) from exc


def parse_vector(data: Any, *, length: int | None = None) -> tuple[Fraction, ...]:
    if not isinstance(data, list) or len(data) > MAX_DIM:
        raise InputError(f"o vetor precisa ser uma lista com até {MAX_DIM} entradas")
    if length is not None and len(data) != length:
        raise InputError(f"o vetor precisa ter {length} entradas")
    return tuple(parse_scalar(x) for x in data)


def parse_matrix(data: Any) -> Matrix:
    """Aceita ``{"rows": [[...]], "aug": k}`` com no máximo 10×10 (mais ``aug`` colunas)."""
    if not isinstance(data, Mapping):
        raise InputError("a matriz precisa ser um objeto {rows, aug}")
    rows = data.get("rows")
    aug = data.get("aug", 0)
    if not isinstance(aug, int) or isinstance(aug, bool) or not 0 <= aug <= MAX_DIM:
        raise InputError(f"'aug' precisa ser um inteiro entre 0 e {MAX_DIM}")
    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_DIM:
        raise InputError(f"'rows' precisa ter de 1 a {MAX_DIM} linhas")
    if not all(isinstance(r, list) and len(r) <= MAX_DIM + aug for r in rows):
        raise InputError(f"cada linha precisa ser uma lista com até {MAX_DIM + aug} entradas")
    try:
        return Matrix(tuple(tuple(parse_scalar(x) for x in r) for r in rows), aug)
    except (TypeError, ValueError) as exc:
        raise InputError(str(exc)) from exc
