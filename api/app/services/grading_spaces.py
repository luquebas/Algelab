"""Gabarito e correção dos exercícios de espaços vetoriais e transformações lineares
(aulas 10–17). Aceita **qualquer resposta matematicamente certa**: qualquer combinação
que dê ``w``, qualquer relação não trivial, qualquer base do subespaço.

O ``enunciado`` sempre tem ``matrix``; o significado depende da ``op``:

==================  ===================================  =====================================
``op``              ``matrix`` (e extras)                ``resposta``
==================  ===================================  =====================================
``combinacao``      ``[v₁ ⋯ v_k | w]`` (vetores nas      ``{"is_combination": bool,
                    colunas)                             "coefficients": [α…] | null}``
``li``              ``[v₁ ⋯ v_k]``                       ``{"independent": bool,
                                                         "relation": [α…] | null}``
``gera``            ``[v₁ ⋯ v_k]``                       ``{"spans": bool}`` (geram ℝⁿ?)
``base``            ``[v₁ ⋯ v_k]``                       ``{"dimension": int,
                                                         "basis": [[…], …]}`` de ger(S)
``nucleo-imagem``   ``[T]``                              ``{"kernel": [[…]], "image": [[…]]}``
``injetora``        ``[T]``                              ``{"injective": bool}``
``sobrejetora``     ``[T]``                              ``{"surjective": bool}``
``imagem-vetor``    ``[T]``; ``v``                       ``{"vector": [...]}`` = T(v)
``matriz-tl``       ``[T]``; ``partida``, ``chegada``    ``{"matrix": M}`` = [T] de B_p p/ B_c
``mudanca-base``    ``I``; ``partida``, ``chegada``      ``{"matrix": M}`` = [I] de B_p p/ B_c
``composicao``      ``[S]``; ``t`` = [T]                 ``{"matrix": M}`` = [S∘T]
``matriz-canonica`` ``[T]`` (o gabarito)                 ``{"matrix": M}``
==================  ===================================  =====================================
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from fractions import Fraction
from typing import Any

from algelab import (
    Matrix,
    change_of_basis,
    compose,
    extract_basis,
    format_fraction,
    independence,
    kernel_image,
    linear_combination,
    rank,
    transformation_matrix,
)
from app.services.matrices import InputError, parse_matrix, parse_vector

Vector = tuple[Fraction, ...]
SPACE_OPS = (
    "combinacao",
    "li",
    "gera",
    "base",
    "nucleo-imagem",
    "injetora",
    "sobrejetora",
    "imagem-vetor",
    "matriz-tl",
    "mudanca-base",
    "composicao",
    "matriz-canonica",
)


# ---------- álgebra ----------


def _columns(m: Matrix) -> list[Vector]:
    return [tuple(m[i, j] for i in range(m.nrows)) for j in range(m.ncoef)]


def _rank(vectors: Sequence[Sequence[Fraction]]) -> int:
    return rank(Matrix.from_rows(vectors)).rank if vectors else 0


def _combine(coeffs: Sequence[Fraction], vectors: Sequence[Vector]) -> Vector:
    n = len(vectors[0])
    return tuple(
        sum((c * v[i] for c, v in zip(coeffs, vectors, strict=True)), Fraction(0)) for i in range(n)
    )


def _apply(m: Matrix, v: Sequence[Fraction]) -> Vector:
    return tuple(sum((m[i, j] * v[j] for j in range(m.ncols)), Fraction(0)) for i in range(m.nrows))


def _vectors_json(vs: Sequence[Sequence[Fraction]]) -> list[list[str]]:
    return [[format_fraction(x) for x in v] for v in vs]


def _bases(enunciado: Mapping[str, Any], key: str) -> list[list[Fraction]] | None:
    raw = enunciado.get(key)
    return None if raw is None else [list(parse_vector(v)) for v in raw]


def _tl_matrix(m: Matrix, enunciado: Mapping[str, Any]) -> Matrix:
    partida, chegada = _bases(enunciado, "partida"), _bases(enunciado, "chegada")
    if enunciado["op"] == "mudanca-base":
        if partida is None:
            raise ValueError("mudança de base sem a base de partida")
        return change_of_basis(partida, chegada).matrix
    return transformation_matrix(m, partida, chegada).matrix


# ---------- gabarito ----------


def space_answer_key(enunciado: Mapping[str, Any]) -> dict[str, Any]:
    op = enunciado["op"]
    m = Matrix.from_json(enunciado["matrix"])
    if op == "combinacao":
        vs, w = _columns(m), tuple(m[i, m.ncols - 1] for i in range(m.nrows))
        ok = _rank(vs) == _rank([*vs, w]) if any(any(v) for v in vs) else not any(w)
        coeffs = linear_combination(vs, w).coefficients if ok else None
        return {
            "is_combination": ok,
            "coefficients": None if coeffs is None else [format_fraction(c) for c in coeffs],
        }
    if op in ("li", "gera", "base"):
        vs = _columns(m)
        r = _rank(vs)
        if op == "li":
            rel = independence(vs).relation
            return {
                "independent": r == len(vs),
                "relation": None if rel is None else [format_fraction(c) for c in rel],
            }
        if op == "gera":
            return {"spans": r == m.nrows}
        b = extract_basis(vs)
        return {"dimension": r, "basis": _vectors_json([vs[i] for i in b.basis])}
    if op in ("nucleo-imagem", "injetora", "sobrejetora"):
        ki = kernel_image(m)
        return {
            "kernel": _vectors_json(ki.kernel_basis),
            "image": _vectors_json(ki.image_basis),
            "injective": ki.injective,
            "surjective": ki.surjective,
        }
    if op == "imagem-vetor":
        return {"vector": [format_fraction(x) for x in _apply(m, parse_vector(enunciado["v"]))]}
    if op in ("matriz-tl", "mudanca-base"):
        return {"matrix": _tl_matrix(m, enunciado).to_json()}
    if op == "composicao":
        return {"matrix": compose(m, parse_matrix(enunciado["t"])).matrix.to_json()}
    if op == "matriz-canonica":
        return {"matrix": m.to_json()}
    raise ValueError(f"op sem gabarito: {op!r}")


# ---------- correção ----------

GradeTuple = tuple[bool, float, str, str | None]  # correto, nota, feedback, conceito do erro


def _bool(resposta: Mapping[str, Any], key: str) -> bool:
    value = resposta.get(key)
    if not isinstance(value, bool):
        raise InputError(f"'{key}' precisa ser true ou false")
    return value


def _vector_list(resposta: Mapping[str, Any], key: str, n: int) -> list[Vector]:
    raw = resposta.get(key) or []
    if not isinstance(raw, list):
        raise InputError(f"'{key}' precisa ser uma lista de vetores")
    return [parse_vector(v, length=n) for v in raw]


def _is_basis_of(candidates: Sequence[Vector], space: Sequence[Vector], dim: int) -> str | None:
    """``None`` se ``candidates`` é base de ``ger(space)`` (de dimensão ``dim``); senão o
    motivo, em pt-BR."""
    if len(candidates) != dim:
        return (
            f"uma base aqui tem {dim} vetor{'es' if dim != 1 else ''}, você deu {len(candidates)}"
        )
    if dim and _rank(candidates) != dim:
        return "os vetores que você deu são LD"
    if dim and _rank([*space, *candidates]) != _rank(space):
        return "algum vetor que você deu não está no subespaço"
    return None


def _combinacao(m: Matrix, resposta: Mapping[str, Any], _: Mapping[str, Any]) -> GradeTuple:
    key = space_answer_key({"op": "combinacao", "matrix": m.to_json()})
    said = _bool(resposta, "is_combination")
    if said != key["is_combination"]:
        msg = (
            "w é combinação linear: o sistema é possível."
            if key["is_combination"]
            else "w não é combinação linear: o sistema [v₁ ⋯ v_k | w] é impossível."
        )
        return False, 0.0, msg, "combinacao-linear"
    if not said:
        return True, 1.0, "Correto: o sistema é impossível.", None
    vs, w = _columns(m), tuple(m[i, m.ncols - 1] for i in range(m.nrows))
    coeffs = parse_vector(resposta.get("coefficients"), length=len(vs))
    if _combine(coeffs, vs) != w:
        got = ", ".join(format_fraction(x) for x in _combine(coeffs, vs))
        return (
            False,
            0.5,
            f"Com esses coeficientes a combinação dá ({got}), não w.",
            "combinacao-linear",
        )
    return True, 1.0, "Correto!", None


def _li(m: Matrix, resposta: Mapping[str, Any], _: Mapping[str, Any]) -> GradeTuple:
    vs = _columns(m)
    independent = _rank(vs) == len(vs)
    said = _bool(resposta, "independent")
    if said != independent:
        msg = (
            f"Os vetores são LI: posto = {len(vs)} = número de vetores."
            if independent
            else f"Os vetores são LD: posto = {_rank(vs)} < {len(vs)} vetores."
        )
        return False, 0.0, msg, "dependencia-linear"
    if independent:
        return True, 1.0, "Correto: só a combinação nula trivial dá 0.", None
    rel = parse_vector(resposta.get("relation"), length=len(vs))
    if not any(rel):
        return False, 0.5, "A relação precisa ter algum coeficiente não nulo.", "dependencia-linear"
    if any(_combine(rel, vs)):
        return (
            False,
            0.5,
            "Com esses coeficientes a combinação não dá o vetor nulo.",
            "dependencia-linear",
        )
    return True, 1.0, "Correto!", None


def _gera(m: Matrix, resposta: Mapping[str, Any], _: Mapping[str, Any]) -> GradeTuple:
    r, n = _rank(_columns(m)), m.nrows
    if _bool(resposta, "spans") == (r == n):
        return True, 1.0, "Correto!", None
    detail = f"posto = {r} {'=' if r == n else '<'} {n} = dim ℝ^{n}"
    return (
        False,
        0.0,
        f"Confira o posto da matriz com os vetores nas colunas: {detail}.",
        "conjunto-gerador",
    )


def _base(m: Matrix, resposta: Mapping[str, Any], _: Mapping[str, Any]) -> GradeTuple:
    vs = _columns(m)
    dim = _rank(vs)
    said = resposta.get("dimension")
    if not isinstance(said, int) or isinstance(said, bool):
        raise InputError("'dimension' precisa ser um inteiro")
    if said != dim:
        return False, 0.0, f"A dimensão é {dim}: é o posto dos vetores.", "base-e-dimensao"
    problem = _is_basis_of(_vector_list(resposta, "basis", m.nrows), vs, dim)
    if problem:
        return (
            False,
            0.5,
            f"A dimensão está certa, mas não é uma base: {problem}.",
            "base-e-dimensao",
        )
    return True, 1.0, "Correto!", None


def _nucleo_imagem(m: Matrix, resposta: Mapping[str, Any], _: Mapping[str, Any]) -> GradeTuple:
    ki = kernel_image(m)
    zero = (Fraction(0),) * m.nrows
    kernel = _vector_list(resposta, "kernel", m.ncols)
    image = _vector_list(resposta, "image", m.nrows)
    msgs: list[str] = []
    if any(_apply(m, v) != zero for v in kernel):
        msgs.append("Núcleo: algum vetor não satisfaz T(v) = 0.")
    elif problem := _is_basis_of(
        kernel, ki.kernel_basis or [(Fraction(0),) * m.ncols], ki.dim_kernel
    ):
        msgs.append(f"Núcleo: {problem} (dim Ker T = {ki.dim_kernel}).")
    if problem := _is_basis_of(image, _columns(m), ki.dim_image):
        msgs.append(f"Imagem: {problem} (dim Im T = {ki.dim_image}).")
    if not msgs:
        return True, 1.0, "Correto!", None
    return False, 1 - len(msgs) / 2, " ".join(msgs), "nucleo-e-imagem"


def _injetora(m: Matrix, resposta: Mapping[str, Any], _: Mapping[str, Any]) -> GradeTuple:
    ki = kernel_image(m)
    if _bool(resposta, "injective") == ki.injective:
        return True, 1.0, "Correto!", None
    return False, 0.0, f"dim Ker T = {ki.dim_kernel}: T é injetora sse Ker T = {{0}}.", "injetora"


def _sobrejetora(m: Matrix, resposta: Mapping[str, Any], _: Mapping[str, Any]) -> GradeTuple:
    ki = kernel_image(m)
    if _bool(resposta, "surjective") == ki.surjective:
        return True, 1.0, "Correto!", None
    return (
        False,
        0.0,
        f"dim Im T = {ki.dim_image} e o contradomínio tem dimensão {m.nrows}.",
        "sobrejetora",
    )


def _imagem_vetor(
    m: Matrix, resposta: Mapping[str, Any], enunciado: Mapping[str, Any]
) -> GradeTuple:
    expected = _apply(m, parse_vector(enunciado["v"]))
    if parse_vector(resposta.get("vector"), length=m.nrows) == expected:
        return True, 1.0, "Correto!", None
    return False, 0.0, "T(v) = [T]·v: confira linha por linha.", "transformacao-matricial"


def _matrix_answer(resposta: Mapping[str, Any], expected: Matrix) -> Matrix:
    answer = parse_matrix(resposta.get("matrix"))
    if (answer.nrows, answer.ncols) != (expected.nrows, expected.ncols):
        raise InputError(f"a resposta precisa ser uma matriz {expected.nrows}×{expected.ncols}")
    return answer


def _matrix_grader(
    expected_of: Callable[[Matrix, Mapping[str, Any]], Matrix], concept: str, hint: str
) -> Callable[[Matrix, Mapping[str, Any], Mapping[str, Any]], GradeTuple]:
    def grader(m: Matrix, resposta: Mapping[str, Any], enunciado: Mapping[str, Any]) -> GradeTuple:
        expected = expected_of(m, enunciado)
        answer = _matrix_answer(resposta, expected)
        if answer == expected:
            return True, 1.0, "Correto!", None
        wrong_cols = [
            j + 1
            for j in range(expected.ncols)
            if any(answer[i, j] != expected[i, j] for i in range(expected.nrows))
        ]
        cols = ", ".join(map(str, wrong_cols))
        nota = 1 - len(wrong_cols) / expected.ncols
        return False, nota, f"{hint} Coluna(s) errada(s): {cols}.", concept

    return grader


SPACE_GRADERS: dict[str, Callable[[Matrix, Mapping[str, Any], Mapping[str, Any]], GradeTuple]] = {
    "combinacao": _combinacao,
    "li": _li,
    "gera": _gera,
    "base": _base,
    "nucleo-imagem": _nucleo_imagem,
    "injetora": _injetora,
    "sobrejetora": _sobrejetora,
    "imagem-vetor": _imagem_vetor,
    "matriz-tl": _matrix_grader(
        _tl_matrix,
        "matriz-de-uma-transformacao",
        "A coluna j é o vetor de coordenadas de T(v_j) na base de chegada.",
    ),
    "mudanca-base": _matrix_grader(
        _tl_matrix,
        "mudanca-de-base",
        "A coluna j é o vetor de coordenadas de v_j (da base de partida) na base de chegada.",
    ),
    "composicao": _matrix_grader(
        lambda m, e: compose(m, parse_matrix(e["t"])).matrix,
        "composicao",
        "[S∘T] = [S]·[T]: primeiro T, então [T] fica à direita.",
    ),
    "matriz-canonica": _matrix_grader(
        lambda m, _: m,
        "transformacoes-do-plano",
        "As colunas de [T] são T(e₁) e T(e₂).",
    ),
}
