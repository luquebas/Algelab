"""Geradores dos exercícios de espaços vetoriais e transformações lineares (aulas 10–17).

Cada função recebe o gerador aleatório e a dificuldade e devolve ``(enunciado_md,
enunciado)``; o gabarito sai de ``answers.answer_key``. As contas são "de prova": bases
saem de matrizes inteiras com determinante ±1, então as coordenadas são inteiras.
"""

from __future__ import annotations

import random
from collections.abc import Callable, Sequence
from fractions import Fraction
from typing import Any

from algelab import Matrix, rank
from algelab.explain import tex, vec
from algelab.transformations import bmatrix, formula

Vector = list[Fraction]
Built = tuple[str, dict[str, Any]]

# Conceito → op (ver grading_spaces.py).
SPACE_CONCEPT_OPS: dict[str, str] = {
    "combinacao-linear": "combinacao",
    "conjunto-gerado": "combinacao",
    "dependencia-linear": "li",
    "conjunto-gerador": "gera",
    "base-e-dimensao": "base",
    "nucleo-e-imagem": "nucleo-imagem",
    "teorema-nucleo-imagem": "nucleo-imagem",
    "injetora": "injetora",
    "sobrejetora": "sobrejetora",
    "transformacao-matricial": "imagem-vetor",
    "matriz-de-uma-transformacao": "matriz-tl",
    "mudanca-de-base": "mudanca-base",
    "composicao": "composicao",
    "transformacoes-do-plano": "matriz-canonica",
}


# ---------- números ----------


def _ints(rng: random.Random, n: int, lo: int = -3, hi: int = 3) -> Vector:
    return [Fraction(rng.randint(lo, hi)) for _ in range(n)]


def _nonzero(rng: random.Random, n: int) -> Vector:
    while True:
        v = _ints(rng, n)
        if any(v):
            return v


def _combo(rng: random.Random, vs: Sequence[Vector], lo: int = -1, hi: int = 1) -> Vector:
    while True:
        cs = [rng.randint(lo, hi) for _ in vs]
        if any(cs):
            return [
                sum((c * v[i] for c, v in zip(cs, vs, strict=True)), Fraction(0))
                for i in range(len(vs[0]))
            ]


def _rank(vs: Sequence[Vector]) -> int:
    return rank(Matrix.from_rows(vs)).rank


def _independent(rng: random.Random, n: int, k: int) -> list[Vector]:
    """k ≤ n vetores LI de ℝⁿ com entradas pequenas."""
    while True:
        vs = [_nonzero(rng, n) for _ in range(k)]
        if _rank(vs) == k:
            return vs


def _unimodular_basis(rng: random.Random, n: int) -> list[Vector]:
    """Base de ℝⁿ cujas coordenadas são sempre inteiras (det = ±1)."""
    e = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    for _ in range(3 * n):
        if n == 1:
            break
        i, j = rng.sample(range(n), 2)
        beta = rng.choice([-1, 1, 2])
        e[i] = [x + beta * y for x, y in zip(e[i], e[j], strict=True)]
    if max(abs(x) for row in e for x in row) > 4:
        return _unimodular_basis(rng, n)
    return [list(col) for col in zip(*e, strict=True)]


def _columns_json(vs: Sequence[Vector], aug: Sequence[Vector] = ()) -> dict[str, Any]:
    cols = [*vs, *aug]
    rows = [[c[i] for c in cols] for i in range(len(cols[0]))]
    return Matrix(tuple(tuple(r) for r in rows), len(aug)).to_json()


def _matrix(rows: Sequence[Vector]) -> Matrix:
    return Matrix(tuple(tuple(r) for r in rows))


def _rank_matrix(rng: random.Random, m: int, n: int, r: int) -> Matrix:
    """Matriz m×n de posto r com entradas pequenas, nenhuma coluna nula."""
    while True:
        basis = _independent(rng, m, r)
        cols = [_combo(rng, basis, -1, 1) for _ in range(n)]
        mat = _matrix([[c[i] for c in cols] for i in range(m)])
        if rank(mat).rank == r and max(abs(x) for row in mat.rows for x in row) <= 6:
            return mat


def _names(base: str, k: int) -> list[str]:
    return [f"{base}_{{{i + 1}}}" for i in range(k)]


def _list(vs: Sequence[Vector], base: str = "v") -> str:
    return ",\\quad ".join(
        f"{n} = {vec(v)}" for n, v in zip(_names(base, len(vs)), vs, strict=True)
    )


def _rn(n: int) -> str:
    return f"\\mathbb{{R}}^{{{n}}}"


# ---------- aulas 10–13 ----------


def _combinacao(rng: random.Random, d: int, concept: str) -> Built:
    n, k = {1: (2, 2), 2: (3, 2), 3: (3, 3)}[d]
    vs = [_nonzero(rng, n) for _ in range(k)]
    w = _combo(rng, vs) if rng.random() < 0.6 else _nonzero(rng, n)
    alphas = ", ".join(_names("\\alpha", k))
    names = ", ".join(_names("v", k))
    if concept == "conjunto-gerado":
        q = f"O vetor $w = {vec(w)}$ pertence a $\\operatorname{{ger}}({names})$?"
    else:
        q = f"O vetor $w = {vec(w)}$ é combinação linear de ${names}$?"
    terms = " + ".join(f"\\alpha_{{{i + 1}}} v_{{{i + 1}}}" for i in range(k))
    md = f"Sejam $${_list(vs)}.$$ {q} Se for, dê escalares ${alphas}$ com $w = {terms}$."
    return md, {"op": "combinacao", "matrix": _columns_json(vs, [w])}


def _li(rng: random.Random, d: int, _: str) -> Built:
    n, k = {1: (2, 2), 2: (3, 3), 3: (4, rng.choice([3, 4]))}[d]
    if rng.random() < 0.5:
        vs = _independent(rng, n, k)
    else:
        vs = _independent(rng, n, k - 1)
        vs.insert(rng.randrange(k), _combo(rng, vs))
    md = (
        f"Os vetores $${_list(vs)}$$ de ${_rn(n)}$ são linearmente independentes? Se forem LD, "
        f"dê escalares $\\alpha_1, \\dots, \\alpha_{{{k}}}$, não todos nulos, com "
        f"$\\alpha_1 v_1 + \\dots + \\alpha_{{{k}}} v_{{{k}}} = 0$."
    )
    return md, {"op": "li", "matrix": _columns_json(vs)}


def _gera(rng: random.Random, d: int, _: str) -> Built:
    n = {1: 2, 2: 3, 3: 3}[d]
    k = n + (d == 3)
    if rng.random() < 0.5:
        vs = _independent(rng, n, n)
        vs += [_combo(rng, vs) for _ in range(k - n)]
    else:
        base = _independent(rng, n, n - 1)
        vs = [*base, *(_combo(rng, base) for _ in range(k - n + 1))]
    rng.shuffle(vs)
    md = f"Os vetores $${_list(vs)}$$ geram ${_rn(n)}$? Justifique pelo posto."
    return md, {"op": "gera", "matrix": _columns_json(vs)}


def _base(rng: random.Random, d: int, _: str) -> Built:
    n, k = {1: (2, 3), 2: (3, 3), 3: (4, 4)}[d]
    r = rng.randint(1, min(n, k) - (d < 3))
    basis = _independent(rng, n, r)
    vs = [*basis, *(_combo(rng, basis) for _ in range(k - r))]
    rng.shuffle(vs)
    names = ", ".join(_names("v", k))
    md = (
        f"Sejam $${_list(vs)}.$$ Encontre uma base e a dimensão de "
        f"$W = \\operatorname{{ger}}({names}) \\subset {_rn(n)}$."
    )
    return md, {"op": "base", "matrix": _columns_json(vs)}


# ---------- aulas 15–17 ----------


def _tl_prompt(t: Matrix) -> str:
    return f"$T: {_rn(t.ncols)} \\to {_rn(t.nrows)}$, $${formula(t)}$$"


def _nucleo_imagem(rng: random.Random, d: int, concept: str) -> Built:
    m, n = {1: (2, 3), 2: (3, 3), 3: (3, 4)}[d]
    t = _rank_matrix(rng, m, n, rng.randint(1, min(m, n)))
    extra = (
        " Confira o Teorema do Núcleo e da Imagem." if concept == "teorema-nucleo-imagem" else ""
    )
    md = f"Seja {_tl_prompt(t)} Encontre uma base do núcleo e uma base da imagem de $T$.{extra}"
    return md, {"op": "nucleo-imagem", "matrix": t.to_json()}


def _injetora(rng: random.Random, d: int, concept: str) -> Built:
    m, n = rng.choice({1: [(2, 2)], 2: [(3, 2), (2, 2), (3, 3)], 3: [(3, 3), (4, 3), (2, 3)]}[d])
    t = _rank_matrix(rng, m, n, rng.randint(max(1, min(m, n) - 1), min(m, n)))
    if concept == "injetora":
        md = f"Seja {_tl_prompt(t)} $T$ é injetora? (Calcule $\\operatorname{{Ker}} T$.)"
        return md, {"op": "injetora", "matrix": t.to_json()}
    md = f"Seja {_tl_prompt(t)} $T$ é sobrejetora? (Calcule $\\dim \\operatorname{{Im}} T$.)"
    return md, {"op": "sobrejetora", "matrix": t.to_json()}


def _imagem_vetor(rng: random.Random, d: int, _: str) -> Built:
    m, n = {1: (2, 2), 2: (2, 3), 3: (3, 3)}[d]
    a = _matrix([_ints(rng, n) for _ in range(m)])
    v = _nonzero(rng, n)
    md = (
        f"Seja $A = {bmatrix(a)}$ e $T_A: {_rn(n)} \\to {_rn(m)}$ a transformação matricial "
        f"$T_A(v) = A\\,v$. Calcule $T_A{vec(v)}$."
    )
    return md, {"op": "imagem-vetor", "matrix": a.to_json(), "v": [str(x) for x in v]}


def _bases_json(vs: Sequence[Vector]) -> list[list[str]]:
    return [[str(x) for x in v] for v in vs]


def _matriz_tl(rng: random.Random, d: int, _: str) -> Built:
    m, n = {1: (2, 2), 2: (3, 2), 3: (3, 2)}[d]
    t = _matrix([_ints(rng, n, -2, 2) for _ in range(m)])
    if not any(any(r) for r in t.rows):
        return _matriz_tl(rng, d, _)
    partida = _unimodular_basis(rng, n) if d != 2 else None
    chegada = _unimodular_basis(rng, m) if d != 1 else None

    def describe(vs: list[Vector] | None, base: str, k: int) -> str:
        return (
            f"a base canônica de ${_rn(k)}$"
            if vs is None
            else f"$\\{{{_list(vs, base).replace(',\\quad', ',')}\\}}$"
        )

    md = (
        f"Seja {_tl_prompt(t)} Encontre $[T]^{{\\mathcal{{B}}_p}}_{{\\mathcal{{B}}_c}}$, onde "
        f"$\\mathcal{{B}}_p$ é {describe(partida, 'v', n)} e $\\mathcal{{B}}_c$ é "
        f"{describe(chegada, 'w', m)}."
    )
    enunciado: dict[str, Any] = {"op": "matriz-tl", "matrix": t.to_json()}
    if partida is not None:
        enunciado["partida"] = _bases_json(partida)
    if chegada is not None:
        enunciado["chegada"] = _bases_json(chegada)
    return md, enunciado


def _mudanca_base(rng: random.Random, d: int, _: str) -> Built:
    n = 3 if d == 3 else 2
    partida = _unimodular_basis(rng, n)
    chegada = None if d == 1 else _unimodular_basis(rng, n)
    destino = (
        f"a base canônica de ${_rn(n)}$"
        if chegada is None
        else f"$\\mathcal{{B}}_c = \\{{{_list(chegada, 'w').replace(',\\quad', ',')}\\}}$"
    )
    md = (
        f"Encontre a matriz de mudança de base $[I]^{{\\mathcal{{B}}_p}}_{{\\mathcal{{B}}_c}}$ de "
        f"$\\mathcal{{B}}_p = \\{{{_list(partida).replace(',\\quad', ',')}\\}}$ para {destino}."
    )
    enunciado: dict[str, Any] = {
        "op": "mudanca-base",
        "matrix": Matrix.identity(n).to_json(),
        "partida": _bases_json(partida),
    }
    if chegada is not None:
        enunciado["chegada"] = _bases_json(chegada)
    return md, enunciado


def _composicao(rng: random.Random, d: int, _: str) -> Built:
    a, b, c = {1: (2, 2, 2), 2: rng.choice([(3, 2, 2), (2, 3, 2)]), 3: (3, 3, 2)}[d]
    s = _matrix([_ints(rng, b, -2, 3) for _ in range(a)])
    t = _matrix([_ints(rng, c, -2, 3) for _ in range(b)])
    md = (
        f"Sejam $T: {_rn(c)} \\to {_rn(b)}$, $${formula(t)},$$ e "
        f"$S: {_rn(b)} \\to {_rn(a)}$, $${formula(s, 'S')}.$$ Encontre a matriz "
        "$[S \\circ T]$ (nas bases canônicas)."
    )
    return md, {"op": "composicao", "matrix": s.to_json(), "t": t.to_json()}


_PLANE: list[tuple[str, list[list[int]]]] = [
    ("a reflexão na origem", [[-1, 0], [0, -1]]),
    ("a reflexão na reta $y = x$", [[0, 1], [1, 0]]),
    ("a reflexão na reta $y = -x$", [[0, -1], [-1, 0]]),
    ("a reflexão no eixo $x$", [[1, 0], [0, -1]]),
    ("a reflexão no eixo $y$", [[-1, 0], [0, 1]]),
    ("a rotação de $90^\\circ$ no sentido anti-horário", [[0, -1], [1, 0]]),
    ("a rotação de $180^\\circ$", [[-1, 0], [0, -1]]),
    ("a rotação de $90^\\circ$ no sentido horário", [[0, 1], [-1, 0]]),
]


def _plane_family(rng: random.Random) -> tuple[str, list[list[Fraction]]]:
    kind = rng.choice(["fixo", "homotetia", "cis-h", "cis-v"])
    k = Fraction(rng.choice([2, 3, -2, 1]))
    if kind == "homotetia":
        k = Fraction(rng.choice([2, 3, 1])) if rng.random() < 0.7 else Fraction(1, 2)
        return f"a homotetia de fator ${tex(k)}$", [[k, Fraction(0)], [Fraction(0), k]]
    if kind == "cis-h":
        return f"o cisalhamento horizontal de fator ${tex(k)}$", [
            [Fraction(1), k],
            [Fraction(0), Fraction(1)],
        ]
    if kind == "cis-v":
        return f"o cisalhamento vertical de fator ${tex(k)}$", [
            [Fraction(1), Fraction(0)],
            [k, Fraction(1)],
        ]
    name, rows = rng.choice(_PLANE)
    return name, [[Fraction(x) for x in r] for r in rows]


def _matriz_canonica(rng: random.Random, d: int, _: str) -> Built:
    first, a = _plane_family(rng)
    if d < 3:
        md = (
            f"Encontre a matriz $[T]$ (na base canônica) de {first}. "
            "Lembre: as colunas de $[T]$ são $T(e_1)$ e $T(e_2)$."
        )
        return md, {"op": "matriz-canonica", "matrix": _matrix(a).to_json()}
    second, b = _plane_family(rng)
    total = _matrix(b) @ _matrix(a)
    md = (
        f"Encontre a matriz (na base canônica) da transformação do plano que aplica "
        f"{first} e, **depois**, {second}."
    )
    return md, {"op": "matriz-canonica", "matrix": total.to_json()}


SPACE_BUILDERS: dict[str, Callable[[random.Random, int, str], Built]] = {
    "combinacao": _combinacao,
    "li": _li,
    "gera": _gera,
    "base": _base,
    "nucleo-imagem": _nucleo_imagem,
    "injetora": _injetora,
    "sobrejetora": _injetora,
    "imagem-vetor": _imagem_vetor,
    "matriz-tl": _matriz_tl,
    "mudanca-base": _mudanca_base,
    "composicao": _composicao,
    "matriz-canonica": _matriz_canonica,
}
