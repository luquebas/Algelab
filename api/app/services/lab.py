"""Laboratório: roda um algoritmo do ``algelab`` e devolve o resultado com os passos.

As chaves são os valores do campo ``algoritmo`` de ``content/concepts.yaml``.

Toda resposta tem:

- ``stages``: etapas do passo a passo, cada uma com ``title``, ``text`` (pt-BR com
  ``$…$``), ``start`` (matriz antes da etapa), ``steps`` e, nas etapas de produto,
  ``factors`` (``[A, B]`` de ``A·B``);
- ``steps``: todos os passos, em ordem (as etapas concatenadas);
- ``matrix``: a matriz no fim; ``conclusion``: a resposta em pt-BR com ``$…$``;
- campos próprios do algoritmo (``rank``, ``inverse``, ``basis``…).
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from fractions import Fraction
from typing import Any

from algelab import (
    EchelonResult,
    Matrix,
    Stage,
    Step,
    change_of_basis,
    compose,
    extract_basis,
    format_fraction,
    gauss,
    independence,
    inverse,
    kernel_image,
    linear_combination,
    rank,
    rref,
    transformation_matrix,
)
from app.schemas import LabIn
from app.services.matrices import MAX_DIM, InputError, parse_matrix, parse_vector


def _steps(steps: Sequence[Step]) -> list[dict[str, Any]]:
    return [s.to_dict() for s in steps]


def _vec(v: Sequence[Fraction]) -> list[str]:
    return [format_fraction(x) for x in v]


def _stage(stage: Stage) -> dict[str, Any]:
    return {
        "title": stage.title,
        "text": stage.text,
        "start": stage.start.to_json(),
        "steps": _steps(stage.steps),
        "factors": None if stage.factors is None else [f.to_json() for f in stage.factors],
    }


def _staged(stages: Sequence[Stage], conclusion: str) -> dict[str, Any]:
    steps = [s for st in stages for s in st.steps]
    last = steps[-1].matrix if steps else stages[-1].start
    return {
        "stages": [_stage(s) for s in stages],
        "steps": _steps(steps),
        "matrix": last.to_json(),
        "conclusion": conclusion,
    }


# ---------- entradas ----------


def _matrix(data: LabIn, field: str = "matrix") -> Matrix:
    raw = getattr(data, field)
    if raw is None:
        raise InputError(f"informe '{field}'")
    return parse_matrix(raw)


def _vectors(raw: list[list[Any]] | None, what: str = "os vetores") -> list[tuple[Fraction, ...]]:
    if not raw:
        raise InputError(f"informe {what}")
    if len(raw) > MAX_DIM:
        raise InputError(f"no máximo {MAX_DIM} vetores")
    vs = [parse_vector(v) for v in raw]
    if any(len(v) != len(vs[0]) or not v for v in vs):
        raise InputError(f"{what} precisam ter o mesmo número de coordenadas")
    return vs


def _run[T](fn: Callable[[], T]) -> T:
    """Erros de domínio do algelab (ValueError) viram 422 com a mensagem em pt-BR."""
    try:
        return fn()
    except ValueError as exc:
        raise InputError(str(exc)) from exc


# ---------- escalonamento (aulas 02–06) ----------

_TEXTS = {
    "escalonamento": (
        "Escalone (eliminação de Gauss)",
        "Coluna a coluna, da esquerda para a direita: escolhemos o **pivô** (trocando linhas "
        "se ele for zero) e zeramos os elementos **abaixo** dele com "
        "$L_i \\to L_i + \\beta L_j$. Depois repetimos na submatriz de baixo.",
    ),
    "rref": (
        "Escalone e reduza (Gauss-Jordan)",
        "Primeiro a eliminação de Gauss (zera abaixo de cada pivô). Depois, da última linha "
        "com pivô para cima, tornamos cada pivô igual a $1$ com $L_i \\to \\beta L_i$ e "
        "zeramos os elementos **acima** dele. A forma escalonada reduzida é única.",
    ),
    "posto": (
        "Escalone e conte as linhas não nulas",
        "O **posto** é o número de linhas não nulas de uma forma escalonada (um pivô por "
        "linha). Escalonamos pela eliminação de Gauss e contamos.",
    ),
}


def _echelon(alg: str, m: Matrix, result: EchelonResult) -> dict[str, Any]:
    title, text = _TEXTS[alg]
    return {
        "pivots": [list(p) for p in result.pivots],
        **_staged([Stage(title, text, m, result.steps)], ""),
    }


def _escalonamento(data: LabIn) -> dict[str, Any]:
    m = _matrix(data)
    out = _echelon("escalonamento", m, gauss(m))
    out["conclusion"] = f"Forma escalonada obtida com {len(out['steps'])} operações elementares."
    return out


def _rref(data: LabIn) -> dict[str, Any]:
    m = _matrix(data)
    out = _echelon("rref", m, rref(m))
    out["conclusion"] = (
        f"Forma escalonada reduzida obtida com {len(out['steps'])} operações elementares."
    )
    return out


def _posto(data: LabIn) -> dict[str, Any]:
    m = _matrix(data)
    result = rank(m)
    out = _echelon("posto", m, result.echelon)
    out["rank"] = result.rank
    out["conclusion"] = (
        f"Posto $= {result.rank}$: a forma escalonada tem {result.rank} linhas não nulas."
    )
    return out


def _inversa(data: LabIn) -> dict[str, Any]:
    a = _matrix(data)
    result = _run(lambda: inverse(a))
    n = a.nrows
    start = a.augment(Matrix.identity(n))
    stage = Stage(
        "Escalone [A | I] até [I | A⁻¹]",
        "Montamos $[\\,A \\mid I\\,]$ e escalonamos **só olhando a parte esquerda**. Se "
        "aparecer uma linha nula à esquerda, $A$ não tem inversa. Senão, continuamos até "
        "$[\\,I \\mid B\\,]$, e $B = A^{-1}$.",
        start,
        result.steps,
    )
    conclusion = (
        "A parte direita é $A^{-1}$."
        if result.invertible
        else "Apareceu linha nula à esquerda: $A$ **não** é invertível."
    )
    return {
        "invertible": result.invertible,
        "inverse": None if result.inverse is None else result.inverse.to_json(),
        **_staged([stage], conclusion),
    }


# ---------- vetores (aulas 10, 11, 13) ----------


def _combinacao(data: LabIn) -> dict[str, Any]:
    vs = _vectors(data.vectors)
    if data.w is None:
        raise InputError("informe o vetor w")
    w = parse_vector(data.w)
    r = _run(lambda: linear_combination(vs, w))
    return {
        "is_combination": r.is_combination,
        "unique": r.unique,
        "coefficients": None if r.coefficients is None else _vec(r.coefficients),
        **_staged(r.stages, r.conclusion),
    }


def _teste_li(data: LabIn) -> dict[str, Any]:
    vs = _vectors(data.vectors)
    r = _run(lambda: independence(vs))
    return {
        "independent": r.independent,
        "rank": r.rank,
        "relation": None if r.relation is None else _vec(r.relation),
        **_staged(r.stages, r.conclusion),
    }


def _base(data: LabIn) -> dict[str, Any]:
    vs = _vectors(data.vectors)
    r = _run(lambda: extract_basis(vs))
    return {
        "basis": list(r.basis),
        "dimension": r.dimension,
        "completion": list(r.completion),
        **_staged(r.stages, r.conclusion),
    }


# ---------- transformações (aulas 15, 16, 17) ----------


def _nucleo_imagem(data: LabIn) -> dict[str, Any]:
    t = _matrix(data)
    r = _run(lambda: kernel_image(t))
    return {
        "kernel": [_vec(v) for v in r.kernel_basis],
        "image": [_vec(v) for v in r.image_basis],
        "injective": r.injective,
        "surjective": r.surjective,
        **_staged(r.stages, r.conclusion),
    }


def _matriz_transformacao(data: LabIn) -> dict[str, Any]:
    """Sem ``matrix``, é a mudança de base (T = I) de ``partida`` para ``chegada``."""
    partida = None if data.partida is None else _vectors(data.partida, "a base de partida")
    chegada = None if data.chegada is None else _vectors(data.chegada, "a base de chegada")
    if data.matrix is None:
        if partida is None:
            raise InputError("informe a matriz de T ou, para mudança de base, a base de partida")
        r = _run(lambda: change_of_basis(partida, chegada))
    else:
        t = _matrix(data)
        r = _run(lambda: transformation_matrix(t, partida, chegada))
    return {
        "images": [_vec(v) for v in r.images],
        "result": r.matrix.to_json(),
        **_staged(r.stages, r.conclusion),
    }


def _composicao(data: LabIn) -> dict[str, Any]:
    s, t = _matrix(data, "s"), _matrix(data, "t")
    r = _run(lambda: compose(s, t))
    return {"result": r.matrix.to_json(), **_staged(r.stages, r.conclusion)}


ALGORITHMS: dict[str, Callable[[LabIn], dict[str, Any]]] = {
    "escalonamento": _escalonamento,
    "rref": _rref,
    "posto": _posto,
    "inversa-gauss-jordan": _inversa,
    "combinacao-linear": _combinacao,
    "teste-li": _teste_li,
    "base-e-dimensao": _base,
    "nucleo-e-imagem": _nucleo_imagem,
    "matriz-transformacao": _matriz_transformacao,
    "composicao-transformacoes": _composicao,
}


def run_lab(algoritmo: str, data: LabIn) -> dict[str, Any]:
    """Executa ``algoritmo``; ``KeyError`` se ele não existe."""
    return {
        "algoritmo": algoritmo,
        "input": data.model_dump(exclude_none=True),
        **ALGORITHMS[algoritmo](data),
    }
