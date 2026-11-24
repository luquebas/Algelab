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

As ``op`` de espaços vetoriais e transformações lineares (combinação, LI, base, núcleo
e imagem, matriz de uma TL, composição…) ficam em ``grading_spaces.py``.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any

from algelab import (
    Matrix,
    Step,
    SystemKind,
    add,
    inverse,
    is_echelon,
    is_rref,
    rank,
    rref,
    scale,
    solve,
    swap,
)
from app.services.grading_spaces import SPACE_GRADERS
from app.services.matrices import InputError, parse_matrix, parse_scalar, parse_vector


@dataclass(frozen=True)
class GradeResult:
    correto: bool
    nota_parcial: float
    feedback: str
    error_step: int | None = None
    error_concept: str | None = None


def _ok(feedback: str = "Correto!") -> GradeResult:
    return GradeResult(True, 1.0, feedback)


def _wrong(
    feedback: str, nota: float = 0.0, *, concept: str | None = None, step: int | None = None
) -> GradeResult:
    """Resposta errada. ``concept`` é o conceito do erro (vai para ``error_concept`` e
    alimenta a recomendação); ``step`` é o passo, quando o aluno mandou os passos."""
    return GradeResult(False, nota, feedback, step, concept)


def _answer_matrix(resposta: Mapping[str, Any], original: Matrix) -> Matrix:
    m = parse_matrix(resposta.get("matrix"))
    if (m.nrows, m.ncols) != (original.nrows, original.ncols):
        raise InputError(f"a resposta precisa ser uma matriz {original.nrows}×{original.ncols}")
    return Matrix(m.rows, original.aug)


MAX_STEPS = 60
_STEP_FUNCS: dict[str, Callable[..., Step]] = {"swap": swap, "scale": scale, "add": add}


def _check_steps(m: Matrix, raw: Any) -> tuple[GradeResult | None, Matrix]:
    """Confere cada passo que o aluno escreveu: a operação é válida e a matriz que ele
    anotou é mesmo o resultado dela aplicada à matriz anterior (a dele).

    Cada passo é ``{"op": "swap"|"scale"|"add", "rows": [i, j], "factor": "3/2",
    "matrix": {"rows": ...}}``, com linhas 0-based como em ``algelab.Step``.
    Devolve o erro no primeiro passo que não confere (``None`` se todos conferem) e a
    última matriz anotada.
    """
    if not isinstance(raw, list) or not 1 <= len(raw) <= MAX_STEPS:
        raise InputError(f"'passos' precisa ser uma lista com 1 a {MAX_STEPS} passos")
    prev = m
    for k, item in enumerate(raw, start=1):
        if not isinstance(item, Mapping):
            raise InputError(f"passo {k}: precisa ser um objeto")
        op, rows, factor = item.get("op"), item.get("rows"), item.get("factor")
        if op not in _STEP_FUNCS:
            raise InputError(f"passo {k}: 'op' precisa ser 'swap', 'scale' ou 'add'")
        if not isinstance(rows, list) or not all(
            isinstance(r, int) and not isinstance(r, bool) for r in rows
        ):
            raise InputError(f"passo {k}: 'rows' precisa ser uma lista de inteiros")
        args: list[Any] = list(rows)
        if op != "swap":
            args.append(parse_scalar(factor))
        claimed = _answer_matrix(item, m)
        partial = 0.5 * (k - 1) / len(raw)
        try:
            expected = _STEP_FUNCS[op](prev, *args)
        except (TypeError, ValueError) as exc:
            return _wrong(
                f"Passo {k}: operação inválida ({exc}).",
                partial,
                concept="operacoes-elementares",
                step=k,
            ), claimed
        if claimed != expected.matrix:
            row = next(i for i in range(m.nrows) if claimed.rows[i] != expected.matrix.rows[i])
            return _wrong(
                f"Passo {k} ({expected.note}): a conta não confere na linha {row + 1}.",
                partial,
                concept="operacoes-elementares",
                step=k,
            ), claimed
        prev = claimed
    return None, prev


def _escalonamento(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    answer = _answer_matrix(resposta, m)
    if not is_echelon(answer):
        return _wrong("A matriz não está na forma escalonada por linhas.", concept="escalonamento")
    if rref(answer).matrix != rref(m).matrix:
        return _wrong(
            "A matriz está escalonada, mas não é equivalente por linhas à original.",
            concept="operacoes-elementares",
        )
    return _ok()


def _rref(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    answer = _answer_matrix(resposta, m)
    if answer == rref(m).matrix:
        return _ok()
    if not is_rref(answer):
        return _wrong("A matriz não está na forma escalonada reduzida por linhas.", concept="rref")
    return _wrong(
        "A matriz está na forma reduzida, mas não é equivalente à original.",
        concept="operacoes-elementares",
    )


RREF_PARTS = ("rref", "posto", "nulidade")


def _int_field(resposta: Mapping[str, Any], key: str) -> int:
    value = resposta.get(key)
    if not isinstance(value, int) or isinstance(value, bool):
        raise InputError(f"'{key}' precisa ser um inteiro")
    return value


def _rref_parts(m: Matrix, resposta: Mapping[str, Any], parts: list[str]) -> GradeResult:
    """Questão com várias partes (ex.: Lista 1, 2: reduzir e calcular posto e nulidade).

    Cada parte vale o mesmo; ``nota_parcial`` é a fração de partes certas.
    """
    r = rank(m).rank
    checks: list[tuple[bool, str, str | None]] = []
    if "rref" in parts:
        result = _rref(m, resposta)
        checks.append((result.correto, result.feedback, result.error_concept))
    if "posto" in parts:
        ok = _int_field(resposta, "rank") == r
        msg = "Posto errado: conte as linhas não nulas da forma escalonada."
        checks.append((ok, msg, "posto"))
    if "nulidade" in parts:
        ok = _int_field(resposta, "nullity") == m.ncoef - r
        checks.append((ok, "Nulidade errada: é o número de colunas menos o posto.", "posto"))
    right = sum(ok for ok, _, _ in checks)
    if right == len(checks):
        return _ok()
    wrong = [(msg, concept) for ok, msg, concept in checks if not ok]
    return _wrong(" ".join(msg for msg, _ in wrong), right / len(checks), concept=wrong[0][1])


def _posto(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    value = resposta.get("rank")
    if not isinstance(value, int) or isinstance(value, bool):
        raise InputError("'rank' precisa ser um inteiro")
    expected = rank(m).rank
    if value == expected:
        return _ok()
    return _wrong(
        "O posto está errado. Conte as linhas não nulas de uma forma escalonada.", concept="posto"
    )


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
        f"A classificação está errada: p_A = {c.rank_a}, p_M = {c.rank_m}, n = {c.n_vars}.",
        concept="teorema-do-posto",
    )


def _solucao(m: Matrix, resposta: Mapping[str, Any]) -> GradeResult:
    result = solve(_system(m))
    c = result.classification
    if _kind(resposta) is not c.kind:
        return _wrong(
            f"A classificação está errada: p_A = {c.rank_a}, p_M = {c.rank_m}, n = {c.n_vars}.",
            concept="teorema-do-posto",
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
        return _wrong(
            "A solução particular não satisfaz o sistema.", 0.5, concept="solucao-parametrica"
        )
    zero = Matrix.from_rows([[0]] * m.nrows)
    if any(a @ column(d) != zero for d in directions):
        return _wrong(
            "Alguma direção não é solução do sistema homogêneo associado.",
            0.5,
            concept="solucao-parametrica",
        )
    if len(directions) != c.n_free or (
        directions and rank(Matrix.from_rows(directions)).rank != len(directions)
    ):
        return _wrong(
            f"São necessárias {c.n_free} direções linearmente independentes "
            f"(uma por variável livre).",
            0.5,
            concept="solucao-parametrica",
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
        return _wrong(
            "A matriz não é invertível: o escalonamento de [A | I] gera linha nula.",
            concept="matriz-inversa",
        )
    if not invertible:
        return _wrong("A matriz é invertível.", concept="matriz-inversa")
    answer = parse_matrix(resposta.get("inverse"))
    if answer == expected:
        return _ok()
    return _wrong("A inversa está errada. Confira se A·B = I.", concept="matriz-inversa")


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
    if grader is None and op not in SPACE_GRADERS:
        raise ValueError(f"enunciado com 'op' desconhecida: {op!r}")
    try:
        m = parse_matrix(enunciado.get("matrix"))
    except InputError as exc:
        raise ValueError(f"enunciado com matriz inválida: {exc}") from exc
    if grader is None:  # espaços vetoriais e transformações lineares (aulas 10–17)
        correto, nota, feedback, concept = SPACE_GRADERS[str(op)](m, resposta, enunciado)
        return GradeResult(correto, nota, feedback, None, concept)
    if "passos" in resposta and op in ("escalonamento", "rref"):
        error, final = _check_steps(m, resposta["passos"])
        if error is not None:
            return error
        # Os passos conferem: a resposta é a última matriz anotada.
        resposta = {**resposta, "matrix": final.to_json()}
    parts = enunciado.get("partes")
    if op == "rref" and parts is not None:
        if not isinstance(parts, list) or not parts or not set(parts) <= set(RREF_PARTS):
            raise ValueError(f"enunciado com 'partes' inválidas: {parts!r}")
        return _rref_parts(m, resposta, parts)
    return grader(m, resposta)


def grade_self_assessment(resposta: Mapping[str, Any]) -> GradeResult:
    """Questão aberta: o aluno informa se acertou (``{"self_assessment": bool}``)."""
    value = resposta.get("self_assessment")
    if not isinstance(value, bool):
        raise InputError("questão aberta: informe 'self_assessment' (true ou false)")
    return GradeResult(value, 1.0 if value else 0.0, "Autoavaliação registrada.")
