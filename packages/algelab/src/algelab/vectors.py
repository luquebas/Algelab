"""Vetores de ℝⁿ: combinação linear (aula 10), teste LI/LD (aula 11) e base e dimensão
(aula 13). Todos viram um sistema linear com os vetores **nas colunas** e são resolvidos
por escalonamento, como nas aulas.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from fractions import Fraction

from algelab.explain import (
    Stage,
    Vector,
    all_steps,
    check_vectors,
    column_matrix,
    combination,
    name,
    tex,
    vec,
)
from algelab.gauss import EchelonResult
from algelab.matrix import Matrix, Scalar, to_fraction
from algelab.rref import rref
from algelab.steps import Step
from algelab.systems import ParametricSolution, SystemKind, solve

ALPHA = r"\alpha"


def _vectors(vectors: Sequence[Sequence[Scalar]]) -> tuple[Vector, ...]:
    return tuple(tuple(to_fraction(x) for x in v) for v in vectors)


def _alphas(k: int) -> str:
    return ", ".join(name("\\alpha", i) for i in range(k))


def _given(vs: Sequence[Vector], base: str = "v") -> str:
    return ",\\ ".join(f"{name(base, i)} = {vec(v)}" for i, v in enumerate(vs))


def _equation(k: int, rhs: str) -> str:
    return (
        combination([Fraction(1)] * k, [name("\\alpha", i) + name("v", i) for i in range(k)])
        + f" = {rhs}"
    )


# ---------- combinação linear (aula 10) ----------


@dataclass(frozen=True, slots=True)
class CombinationResult:
    vectors: tuple[Vector, ...]
    target: Vector
    is_combination: bool
    unique: bool
    coefficients: Vector | None  # uma escolha de α (parâmetros = 0 se houver vários)
    solution: ParametricSolution | None
    kind: SystemKind
    stages: tuple[Stage, ...]
    conclusion: str

    @property
    def steps(self) -> tuple[Step, ...]:
        return all_steps(self.stages)

    @property
    def matrix(self) -> Matrix:
        return self.stages[-1].steps[-1].matrix if self.steps else self.stages[-1].start


def linear_combination(
    vectors: Sequence[Sequence[Scalar]], target: Sequence[Scalar]
) -> CombinationResult:
    """``w`` é combinação linear de ``v₁, …, v_k``? Resolve ``α₁v₁ + ⋯ + α_kv_k = w``."""
    vs = _vectors(vectors)
    n = check_vectors(vs)
    w = tuple(to_fraction(x) for x in target)
    if len(w) != n:
        raise ValueError(f"w precisa ter {n} coordenadas, como os vetores v")
    k = len(vs)
    start = column_matrix(vs, [w])
    result = solve(start)
    stage = Stage(
        "Monte o sistema",
        f"Queremos ${_alphas(k)}$ com ${_equation(k, 'w')}$, onde ${_given(vs)}$ e "
        f"$w = {vec(w)}$. Cada vetor vira uma **coluna** da matriz aumentada "
        f"$[\\,{' \\ '.join(name('v', i) for i in range(k))} \\mid w\\,]$: a coluna $j$ "
        r"guarda os coeficientes de $\alpha_j$ e a última, "
        "os termos independentes. Escalonamos até a forma reduzida.",
        start,
        result.steps,
    )
    names = [name("v", i) for i in range(k)]
    sol = result.solution
    if sol is None:
        conclusion = (
            f"O sistema é **impossível** (posto de A = {result.classification.rank_a} "
            f"≠ posto de M = {result.classification.rank_m}): $w$ **não** é combinação "
            f"linear de ${', '.join(names)}$, ou seja, "
            f"$w \\notin \\operatorname{{ger}}({', '.join(names)})$."
        )
        return CombinationResult(
            vs, w, False, False, None, None, result.classification.kind, (stage,), conclusion
        )
    coeffs = sol.particular
    unique = not sol.directions
    expr = combination(coeffs, names)
    if unique:
        conclusion = (
            f"Sistema **possível e determinado**: a combinação é única, $w = {expr}$ "
            f"(${', '.join(f'{name(ALPHA, i)} = {tex(c)}' for i, c in enumerate(coeffs))}$)."
        )
    else:
        free = ", ".join(name("\\alpha", f) for f in sol.free_vars)
        conclusion = (
            f"Sistema **possível e indeterminado**: $w$ é combinação linear de **mais de uma "
            f"maneira** (${free}$ livre{'s' if len(sol.free_vars) > 1 else ''}). "
            f"Tomando ${free} = 0$: $w = {expr}$."
        )
    return CombinationResult(
        vs, w, True, unique, coeffs, sol, result.classification.kind, (stage,), conclusion
    )


# ---------- dependência linear (aula 11) ----------


@dataclass(frozen=True, slots=True)
class IndependenceResult:
    vectors: tuple[Vector, ...]
    rank: int
    independent: bool
    relation: Vector | None  # α não todos nulos com Σ αᵢvᵢ = 0 (se LD)
    dependent: int | None  # índice de um vetor que é combinação dos demais (se LD)
    stages: tuple[Stage, ...]
    conclusion: str

    @property
    def steps(self) -> tuple[Step, ...]:
        return all_steps(self.stages)


def independence(vectors: Sequence[Sequence[Scalar]]) -> IndependenceResult:
    """Teste LI/LD: a combinação linear nula ``Σ αᵢvᵢ = 0`` só tem a solução trivial?"""
    vs = _vectors(vectors)
    n = check_vectors(vs)
    k = len(vs)
    zero = tuple(Fraction(0) for _ in range(n))
    start = column_matrix(vs, [zero])
    result = solve(start)
    sol = result.solution
    assert sol is not None  # sistema homogêneo é sempre possível
    rank = result.classification.rank_a
    extra = (
        f" Como são {k} vetores em $\\mathbb{{R}}^{{{n}}}$ e $k > n$, já sabemos que o "
        "conjunto é LD (sistema homogêneo com mais incógnitas que equações); o "
        "escalonamento mostra uma relação."
        if k > n
        else ""
    )
    stage = Stage(
        "Monte o sistema homogêneo",
        f"Consideramos a combinação linear nula ${_equation(k, '0')}$, com ${_given(vs)}$. "
        "Os vetores viram as **colunas** e a última coluna é nula. O conjunto é **LI** se "
        "a única solução é a trivial (posto = número de vetores, sem variáveis livres)." + extra,
        start,
        result.steps,
    )
    names = [name("v", i) for i in range(k)]
    if not sol.directions:
        conclusion = (
            f"Posto = {rank} = número de vetores: só a solução trivial "
            f"${' = '.join(name(ALPHA, i) for i in range(k))} = 0$. "
            f"O conjunto $\\{{{', '.join(names)}\\}}$ é **LI**."
        )
        return IndependenceResult(vs, rank, True, None, None, (stage,), conclusion)
    f = sol.free_vars[0]
    relation = sol.directions[0]  # parâmetro da 1ª variável livre = 1, os demais = 0
    others = [c for c in range(k) if c != f and relation[c] != 0]
    as_combo = combination([-relation[c] for c in others], [names[c] for c in others])
    conclusion = (
        f"Posto = {rank} < {k} vetores: há variável livre (${name(ALPHA, f)}$), "
        f"logo há soluções não triviais e o conjunto é **LD**. Tomando "
        f"${name(ALPHA, f)} = 1$: ${combination(relation, names)} = 0$, ou seja, "
        f"${names[f]} = {as_combo}$ (Teorema 2: um vetor é combinação linear dos demais)."
    )
    return IndependenceResult(vs, rank, False, relation, f, (stage,), conclusion)


# ---------- base e dimensão (aula 13) ----------


@dataclass(frozen=True, slots=True)
class BasisResult:
    vectors: tuple[Vector, ...]
    basis: tuple[int, ...]  # índices dos vetores que formam a base de ger(S)
    dimension: int
    redundant: tuple[tuple[int, Vector], ...]  # (j, coeficientes de v_j nos vetores da base)
    completion: tuple[int, ...]  # índices i dos eᵢ canônicos que completam a base de ℝⁿ
    echelon: EchelonResult
    stages: tuple[Stage, ...]
    conclusion: str

    @property
    def steps(self) -> tuple[Step, ...]:
        return all_steps(self.stages)


def extract_basis(vectors: Sequence[Sequence[Scalar]]) -> BasisResult:
    """Base e dimensão de ``ger(v₁, …, v_k)`` (Teorema 3: extrair de um gerador) e como
    completá-la a uma base de ℝⁿ (Teorema 5), num único escalonamento de
    ``[v₁ ⋯ v_k | e₁ ⋯ eₙ]``: as colunas com pivô são escolhidas da esquerda para a
    direita, então primeiro entram os vᵢ que não dependem dos anteriores."""
    vs = _vectors(vectors)
    n = check_vectors(vs)
    k = len(vs)
    identity = [tuple(Fraction(int(i == j)) for i in range(n)) for j in range(n)]
    start = column_matrix(vs, identity)
    echelon = rref(start)
    pivot_cols = [c for _, c in echelon.pivots]
    basis = tuple(c for c in pivot_cols if c < k)
    completion = tuple(c - k for c in pivot_cols if c >= k)
    r = echelon.matrix
    row_of = {c: row for row, c in echelon.pivots}
    redundant = tuple(
        (j, tuple(r[row_of[b], j] for b in basis)) for j in range(k) if j not in basis
    )
    stage = Stage(
        "Escalone os vetores lado a lado",
        f"Com ${_given(vs)}$ nas **colunas**, seguidos da base canônica "
        f"$e_1, \\dots, e_{{{n}}}$ de $\\mathbb{{R}}^{{{n}}}$ à direita da barra. Na forma "
        "reduzida, uma coluna **com pivô** não é combinação das anteriores e uma coluna "
        "**sem pivô** é (os números dela são os coeficientes). Assim lemos, de uma vez, "
        "uma base de $\\operatorname{ger}(S)$ (Teorema 3) e os $e_i$ que a completam até "
        f"uma base de $\\mathbb{{R}}^{{{n}}}$ (Teorema 5).",
        start,
        echelon.steps,
    )
    names = [name("v", i) for i in range(k)]
    base_names = [names[b] for b in basis]
    if basis:
        parts = [
            f"As colunas com pivô entre os $v_i$ são as de ${', '.join(base_names)}$: "
            f"$\\mathcal{{B}} = \\{{{', '.join(base_names)}\\}}$ é uma base de "
            f"$\\operatorname{{ger}}({', '.join(names)})$ e "
            f"$\\dim \\operatorname{{ger}}(S) = {len(basis)}$."
        ]
    else:
        parts = [
            "Todos os vetores são nulos: $\\operatorname{ger}(S) = \\{0\\}$, que tem "
            "dimensão $0$ (base vazia)."
        ]
    for j, coeffs in redundant:
        parts.append(f"${names[j]} = {combination(coeffs, base_names)}$ (coluna sem pivô).")
    if completion:
        es = ", ".join(f"e_{{{i + 1}}}" for i in completion)
        parts.append(
            f"Para uma base de $\\mathbb{{R}}^{{{n}}}$, acrescente ${es}$: "
            f"$\\{{{', '.join([*base_names, es])}\\}}$."
        )
    else:
        parts.append(
            f"Esses vetores já geram $\\mathbb{{R}}^{{{n}}}$: "
            f"é uma base de $\\mathbb{{R}}^{{{n}}}$."
        )
    return BasisResult(
        vs, basis, len(basis), redundant, completion, echelon, (stage,), " ".join(parts)
    )
