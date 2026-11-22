"""Correção no servidor com ``algelab``. O cliente nunca decide se acertou.

O ``enunciado`` estruturado de um exercício computável é ``{"op": ..., "matrix": {...}}``.
Formato da ``resposta`` esperado para cada ``op``:

=================  ===============================================================
``escalonamento``  ``{"matrix": M}``: forma escalonada equivalente por linhas
``rref``           ``{"matrix": M}``: a forma escalonada reduzida (é única)
``posto``          ``{"rank": int}``
``classificacao``  ``{"kind": "SPD" | "SPI" | "SI"}`` do sistema [A | b]
``solucao``        ``{"kind", "particular": [...], "directions": [[...], ...]}``
``inversa``        ``{"invertible": bool, "inverse": M | null}``
=================  ===============================================================

Para ``solucao`` aceita qualquer forma paramétrica equivalente: a solução particular
precisa satisfazer o sistema e as direções precisam ser uma base do espaço das soluções
do homogêneo.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from algelab import Matrix, SystemKind, inverse, is_echelon, is_rref, rank, rref, solve
from app.services.matrices import InputError, parse_matrix, parse_vector


@dataclass(frozen=True)
class GradeResult:
    correto: bool
    nota_parcial: float
    feedback: str
    error_step: int | None = None
    error_concept: str | None = None


def _ok(feedback: str = "Correto!") -> GradeResult:
    return GradeResult(True, 1.0, feedback)


def _wrong(feedback: str, nota: float = 0.0) -> GradeResult:
    return GradeResult(False, nota, feedback)


def _answer_matrix(resposta: Mapping[str, Any], original: Matrix) -> Matrix:
    m = parse_matrix(resposta.get("matrix"))
    if (m.nrows, m.ncols) != (original.nrows, original.ncols):
        raise InputError(f"a resposta precisa ser uma matriz {original.nrows}×{original.ncols}")
    return Matrix(m.rows, original.aug)


def _escalonamento(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    answer = _answer_matrix(resposta, m)
    if not is_echelon(answer):
        return _wrong("A matriz não está na forma escalonada por linhas.")
    if rref(answer).matrix != rref(m).matrix:
        return _wrong("A matriz está escalonada, mas não é equivalente por linhas à original.")
    return _ok()


def _rref(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    answer = _answer_matrix(resposta, m)
    if answer == rref(m).matrix:
        return _ok()
    if not is_rref(answer):
        return _wrong("A matriz não está na forma escalonada reduzida por linhas.")
    return _wrong("A matriz está na forma reduzida, mas não é equivalente à original.")


def _posto(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    value = resposta.get("rank")
    if not isinstance(value, int) or isinstance(value, bool):
        raise InputError("'rank' precisa ser um inteiro")
    expected = rank(m).rank
    if value == expected:
        return _ok()
    return _wrong("O posto está errado. Conte as linhas não nulas de uma forma escalonada.")


def _kind(resposta: Mapping[str, Any]) -> SystemKind:
    kind = resposta.get("kind")
    if kind not in set(SystemKind):
        raise InputError("'kind' precisa ser 'SPD', 'SPI' ou 'SI'")
    return SystemKind(kind)


def _system(m: Matrix) -> Matrix:
    if m.aug != 1:
        raise ValueError("o enunciado precisa ser uma matriz aumentada [A | b]")
    return m


def _classificacao(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    result = solve(_system(m))
    c = result.classification
    if _kind(resposta) is c.kind:
        return _ok()
    return _wrong(
        f"A classificação está errada: p_A = {c.rank_a}, p_M = {c.rank_m}, n = {c.n_vars}."
    )


def _solucao(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    result = solve(_system(m))
    c = result.classification
    if _kind(resposta) is not c.kind:
        return _wrong(
            f"A classificação está errada: p_A = {c.rank_a}, p_M = {c.rank_m}, n = {c.n_vars}."
        )
    if c.kind is SystemKind.SI:
        return _ok()
    n = c.n_vars
    particular = parse_vector(resposta.get("particular"), length=n)
    raw_dirs = resposta.get("directions", [])
    if not isinstance(raw_dirs, list):
        raise InputError("'directions' precisa ser uma lista de vetores")
    directions = [parse_vector(d, length=n) for d in raw_dirs]

    a = m.coefficients()

    def column(v: tuple[Any, ...]) -> Matrix:
        return Matrix.from_rows([[x] for x in v])

    if a @ column(particular) != m.augmented_part():
        return _wrong("A solução particular não satisfaz o sistema.", 0.5)
    zero = Matrix.from_rows([[0]] * m.nrows)
    if any(a @ column(d) != zero for d in directions):
        return _wrong("Alguma direção não é solução do sistema homogêneo associado.", 0.5)
    if len(directions) != c.n_free or (
        directions and rank(Matrix.from_rows(directions)).rank != len(directions)
    ):
        return _wrong(
            f"São necessárias {c.n_free} direções linearmente independentes "
            f"(uma por variável livre).",
            0.5,
        )
    return _ok()


def _inversa(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    invertible = resposta.get("invertible")
    if not isinstance(invertible, bool):
        raise InputError("'invertible' precisa ser true ou false")
    expected = inverse(m).inverse
    if expected is None:
        if not invertible:
            return _ok()
        return _wrong("A matriz não é invertível: o escalonamento de [A | I] gera linha nula.")
    if not invertible:
        return _wrong("A matriz é invertível.")
    answer = parse_matrix(resposta.get("inverse"))
    if answer == expected:
        return _ok()
    return _wrong("A inversa está errada. Confira se A·B = I.")


GRADERS: dict[str, Callable[[Matrix, Mapping[str, Any]], GradeResult]] = {
    "escalonamento": _escalonamento,
    "rref": _rref,
    "posto": _posto,
    "classificacao": _classificacao,
    "solucao": _solucao,
    "inversa": _inversa,
}


def grade(enunciado: Mapping[str, Any], resposta: Mapping[str, Any]) -> GradeResult:
    """Corrige ``resposta``. ``InputError`` se a resposta está malformada;
    ``ValueError`` se o enunciado do exercício é inválido (erro de dados, não do aluno)."""
    op = enunciado.get("op")
    grader = GRADERS.get(op) if isinstance(op, str) else None
    if grader is None:
        raise ValueError(f"enunciado com 'op' desconhecida: {op!r}")
    try:
        m = parse_matrix(enunciado.get("matrix"))
    except InputError as exc:
        raise ValueError(f"enunciado com matriz inválida: {exc}") from exc
    return grader(m, resposta)


def grade_self_assessment(resposta: Mapping[str, Any]) -> GradeResult:
    """Questão aberta: o aluno informa se acertou (``{"self_assessment": bool}``)."""
    value = resposta.get("self_assessment")
    if not isinstance(value, bool):
        raise InputError("questão aberta: informe 'self_assessment' (true ou false)")
    return GradeResult(value, 1.0 if value else 0.0, "Autoavaliação registrada.")
