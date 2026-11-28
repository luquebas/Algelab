"""Resolução de um exercício computável: o gabarito em Markdown/LaTeX e, quando há um
algoritmo equivalente, a entrada do laboratório que o resolve passo a passo.

O gabarito é o mesmo da correção (``answers.answer_key``); aqui só muda a apresentação.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from app.services.answers import answer_key


@dataclass(frozen=True)
class LabLink:
    """Algoritmo de ``POST /lab/{algoritmo}`` e o corpo (formato de ``LabIn``)."""

    algoritmo: str
    input: dict[str, Any]


@dataclass(frozen=True)
class Solution:
    resolucao_md: str
    lab: LabLink | None


# ---------- LaTeX ----------


def _tex_number(x: str) -> str:
    """``"-3/2"`` → ``-\\frac{3}{2}``."""
    sign, body = ("-", x[1:]) if x.startswith("-") else ("", x)
    if "/" in body:
        num, den = body.split("/")
        return f"{sign}\\frac{{{num}}}{{{den}}}"
    return f"{sign}{body}"


def tex_matrix(m: Mapping[str, Any]) -> str:
    """Matriz em JSON (``Matrix.to_json``) → LaTeX; a aumentada ganha a barra vertical."""
    rows: list[list[str]] = m["rows"]
    aug = int(m.get("aug", 0))
    body = " \\\\ ".join(" & ".join(_tex_number(x) for x in r) for r in rows)
    if aug == 0:
        return f"\\begin{{bmatrix}} {body} \\end{{bmatrix}}"
    n = len(rows[0]) if rows else 0
    spec = "c" * (n - aug) + "|" + "c" * aug
    return f"\\left[\\begin{{array}}{{{spec}}} {body} \\end{{array}}\\right]"


def tex_vector(v: Sequence[str]) -> str:
    return "(" + ", ".join(_tex_number(x) for x in v) + ")"


def _tex_vectors(vs: Sequence[Sequence[str]]) -> str:
    return "\\{" + ",\\ ".join(tex_vector(v) for v in vs) + "\\}" if vs else "\\{\\}"


def _span_basis(vs: Sequence[Sequence[str]], what: str) -> str:
    if not vs:
        return f"{what} $= \\{{0\\}}$ (base vazia, dimensão 0)."
    return f"Uma base de {what}: ${_tex_vectors(vs)}$ (dimensão {len(vs)})."


def _yes(flag: bool) -> str:
    return "sim" if flag else "não"


def _combination(coefs: Sequence[str], names: Sequence[str]) -> str:
    return " + ".join(f"({_tex_number(c)})\\,{n}" for c, n in zip(coefs, names, strict=True))


# ---------- gabarito em Markdown ----------


def _system_solution(key: Mapping[str, Any], enunciado: Mapping[str, Any]) -> str:
    particular: list[str] = key["particular"]
    directions: list[list[str]] = key["directions"]
    names = enunciado.get("variables") or [f"x_{{{i + 1}}}" for i in range(len(particular))]
    x = "(" + ", ".join(names) + ")"
    if not directions:
        return f"Solução única: $${x} = {tex_vector(particular)}.$$"
    params = [f"t_{{{i + 1}}}" for i in range(len(directions))]
    terms = " + ".join(f"{p}\\,{tex_vector(d)}" for p, d in zip(params, directions, strict=True))
    return (
        f"Solução geral, com ${', '.join(params)} \\in \\mathbb{{R}}$:"
        f"$${x} = {tex_vector(particular)} + {terms}.$$"
    )


def solution_markdown(enunciado: Mapping[str, Any], key: Mapping[str, Any]) -> str:
    op = enunciado["op"]
    if op == "rref":
        return (
            f"Forma escalonada reduzida:$${tex_matrix(key['matrix'])}$$"
            f"Posto: **{key['rank']}**. Variáveis livres (nulidade): **{key['nullity']}**."
        )
    if op == "escalonamento":
        return (
            f"Uma forma escalonada (não é única; a sua pode ser outra, equivalente):"
            f"$${tex_matrix(key['matrix'])}$$"
        )
    if op == "posto":
        return f"Posto: **{key['rank']}**."
    if op in ("classificacao", "solucao"):
        kinds = {
            "SPD": "**SPD**: sistema possível e determinado (uma única solução).",
            "SPI": "**SPI**: sistema possível e indeterminado (infinitas soluções).",
            "SI": "**SI**: sistema impossível (nenhuma solução).",
        }
        text = kinds[key["kind"]]
        if op == "solucao" and "particular" in key:
            text += "\n\n" + _system_solution(key, enunciado)
        return text
    if op == "inversa":
        if not key["invertible"]:
            return "A matriz **não é invertível**: o posto é menor que a ordem."
        return f"$$A^{{-1}} = {tex_matrix(key['inverse'])}$$"
    if op == "combinacao":
        if not key["is_combination"]:
            return "$w$ **não é** combinação linear dos vetores dados."
        coefs: list[str] = key["coefficients"]
        names = [f"v_{{{i + 1}}}" for i in range(len(coefs))]
        return f"$w$ **é** combinação linear:$$w = {_combination(coefs, names)}.$$"
    if op == "li":
        if key["independent"]:
            return "Os vetores são **linearmente independentes (LI)**."
        rel: list[str] = key["relation"]
        names = [f"v_{{{i + 1}}}" for i in range(len(rel))]
        return f"Os vetores são **LD**. Uma relação:$${_combination(rel, names)} = 0.$$"
    if op == "gera":
        return f"Os vetores geram o espaço? **{_yes(key['spans'])}**."
    if op == "base":
        return _span_basis(key["basis"], "$\\operatorname{ger}(S)$")
    if op in ("nucleo-imagem", "injetora", "sobrejetora"):
        return "\n\n".join(
            [
                _span_basis(key["kernel"], "$\\ker T$"),
                _span_basis(key["image"], "$\\operatorname{Im} T$"),
                f"Injetora: **{_yes(key['injective'])}**. "
                f"Sobrejetora: **{_yes(key['surjective'])}**.",
            ]
        )
    if op == "imagem-vetor":
        return f"$$T(v) = {tex_vector(key['vector'])}$$"
    if op in ("matriz-tl", "mudanca-base", "composicao", "matriz-canonica"):
        return f"$${tex_matrix(key['matrix'])}$$"
    raise ValueError(f"op sem resolução: {op!r}")


# ---------- laboratório ----------

_MATRIX_LAB = {
    "escalonamento": "escalonamento",
    "rref": "rref",
    "classificacao": "rref",
    "solucao": "rref",
    "posto": "posto",
    "inversa": "inversa-gauss-jordan",
    "nucleo-imagem": "nucleo-e-imagem",
    "injetora": "nucleo-e-imagem",
    "sobrejetora": "nucleo-e-imagem",
}


def _columns(m: Mapping[str, Any]) -> list[list[str]]:
    rows: list[list[str]] = m["rows"]
    return [list(col) for col in zip(*rows, strict=True)]


def lab_link(enunciado: Mapping[str, Any]) -> LabLink | None:
    """Entrada do laboratório que resolve o exercício; ``None`` se não houver algoritmo."""
    op, m = enunciado["op"], enunciado["matrix"]
    if op in _MATRIX_LAB:
        return LabLink(_MATRIX_LAB[op], {"matrix": m})
    if op == "combinacao":
        cols = _columns(m)
        return LabLink("combinacao-linear", {"vectors": cols[:-1], "w": cols[-1]})
    if op in ("li", "gera"):
        return LabLink("teste-li", {"vectors": _columns(m)})
    if op == "base":
        return LabLink("base-e-dimensao", {"vectors": _columns(m)})
    if op in ("matriz-tl", "mudanca-base"):
        body: dict[str, Any] = {} if op == "mudanca-base" else {"matrix": m}
        for k in ("partida", "chegada"):
            if enunciado.get(k) is not None:
                body[k] = enunciado[k]
        return LabLink("matriz-transformacao", body)
    if op == "composicao":
        return LabLink("composicao-transformacoes", {"s": m, "t": enunciado["t"]})
    return None  # imagem-vetor, matriz-canonica


def solve_exercise(enunciado: Mapping[str, Any]) -> Solution:
    """Resolução do exercício. O gabarito é recalculado com ``answer_key`` (puro e barato)
    em vez de lido de ``exercises.resposta``: assim exercícios gravados antes de um campo
    novo do gabarito (ex.: ``nullity``) também mostram a resolução completa."""
    return Solution(solution_markdown(enunciado, answer_key(enunciado)), lab_link(enunciado))
