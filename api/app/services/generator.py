"""Gerador de exercícios por conceito, determinístico pela semente.

Construção: escolhe-se a forma escalonada reduzida R desejada (posto, pivôs, tipo do
sistema) e embaralha-se com uma matriz inteira E de determinante ±1, produto de operações
elementares: M = E·R. Assim o enunciado tem entradas inteiras pequenas e a RREF de M é R
(contas "de prova"). O gabarito sai de ``answers.answer_key``, a mesma função do importador.
"""

from __future__ import annotations

import random
from dataclasses import dataclass
from fractions import Fraction
from typing import Any

from algelab import Matrix, is_echelon
from app.services.answers import answer_key
from app.services.generator_spaces import SPACE_BUILDERS, SPACE_CONCEPT_OPS

# Conceito → op do exercício gerado.
GENERATED_OPS: dict[str, str] = {
    "escalonamento": "escalonamento",
    "gauss": "escalonamento",
    "rref": "rref",
    "posto": "posto",
    "teorema-do-posto": "classificacao",
    "solucao-parametrica": "solucao",
    "sistemas-homogeneos": "solucao",
    "matriz-inversa": "inversa",
    **SPACE_CONCEPT_OPS,  # aulas 10–17 (generator_spaces.py)
}

# Maior |entrada| aceita no enunciado, por dificuldade.
BOUND = {1: 9, 2: 12, 3: 20}

PROMPTS = {
    "escalonamento": "Escalone a matriz abaixo até uma forma escalonada por linhas:",
    "rref": "Encontre a forma escalonada reduzida por linhas da matriz:",
    "posto": "Calcule o posto da matriz:",
    "classificacao": "Classifique o sistema como SPD, SPI ou SI:",
    "solucao": (
        "Resolva o sistema por escalonamento. Se ele for possível e indeterminado, "
        "dê a solução na forma paramétrica:"
    ),
    "inversa": "Verifique se a matriz é invertível e, se for, calcule a inversa por Gauss-Jordan:",
}


class UnknownConcept(ValueError):
    """O conceito não tem gerador."""


@dataclass(frozen=True)
class GeneratedExercise:
    id: str
    concept_slug: str
    dificuldade: int
    seed: int
    enunciado_md: str
    enunciado: dict[str, Any]
    resposta: dict[str, Any]


Rows = list[list[Fraction]]


def _mul(a: Rows, b: Rows) -> Rows:
    return [
        [sum((a[i][k] * b[k][j] for k in range(len(b))), Fraction(0)) for j in range(len(b[0]))]
        for i in range(len(a))
    ]


def _unimodular(rng: random.Random, n: int, steps: int) -> Rows:
    """Matriz inteira n×n com determinante ±1 (produto de trocas e Li → Li + βLj)."""
    e = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    if n == 1:
        return e
    for _ in range(steps):
        i, j = rng.sample(range(n), 2)
        if rng.random() < 0.2:
            e[i], e[j] = e[j], e[i]
        else:
            beta = rng.choice([-2, -1, 1, 2])
            e[i] = [x + beta * y for x, y in zip(e[i], e[j], strict=True)]
    return e


def _rref_form(
    rng: random.Random, nrows: int, ncols: int, pivots: list[int], free: tuple[int, int] = (-3, 3)
) -> Rows:
    """RREF com pivôs nas colunas ``pivots`` (crescentes), entradas livres inteiras."""
    r = [[Fraction(0)] * ncols for _ in range(nrows)]
    for i, p in enumerate(pivots):
        r[i][p] = Fraction(1)
        for j in range(p + 1, ncols):
            if j not in pivots:
                r[i][j] = Fraction(rng.randint(*free))
    return r


def _scramble(rng: random.Random, r: Rows, dificuldade: int, *, require_work: bool) -> Rows:
    """E·R com entradas até ``BOUND`` e (se pedido) que ainda não esteja escalonada."""
    n = len(r)
    for _ in range(200):
        m = _mul(_unimodular(rng, n, 2 * n + dificuldade), r)
        if max(abs(x) for row in m for x in row) > BOUND[dificuldade]:
            continue
        if require_work and is_echelon(Matrix(tuple(tuple(row) for row in m))):
            continue
        return m
    raise RuntimeError("não achei um embaralhamento dentro dos limites")  # pragma: no cover


def _matrix_exercise(rng: random.Random, dificuldade: int) -> Rows:
    nrows, ncols = {1: (2, 3), 2: (3, 4), 3: (4, 5)}[dificuldade]
    r = {1: 2, 2: rng.choice([2, 3]), 3: rng.choice([2, 3, 4])}[dificuldade]
    pivots = sorted(rng.sample(range(ncols), r))
    return _scramble(rng, _rref_form(rng, nrows, ncols, pivots), dificuldade, require_work=True)


def _system(rng: random.Random, dificuldade: int, *, homogeneous: bool) -> tuple[Rows, str]:
    n = {1: 2, 2: 3, 3: 4}[dificuldade]
    neqs = n if dificuldade < 3 else rng.choice([3, 4])
    kinds = ["SPD", "SPI"] if homogeneous else ["SPD", "SPI", "SI"]
    if neqs < n:
        kinds = [k for k in kinds if k != "SPD"]
    kind = rng.choice(kinds)
    rank_a = n if kind == "SPD" else rng.randint(1, min(neqs, n) - (kind == "SPI"))
    if kind == "SI":
        rank_a = min(rank_a, neqs - 1)
    for _ in range(200):
        pivots = sorted(rng.sample(range(n), rank_a))  # SPD: rank_a = n, todas as colunas
        r = _rref_form(rng, neqs, n + 1, pivots)
        for i in range(neqs):  # coluna b
            r[i][n] = Fraction(0) if homogeneous or i >= rank_a else Fraction(rng.randint(-4, 4))
        if kind == "SI":
            r[rank_a][n] = Fraction(1)
        # Toda incógnita aparece em alguma equação (E·R tem coluna nula sse R tem).
        if any(all(row[j] == 0 for row in r) for j in range(n)):
            continue
        m = _scramble(rng, r, dificuldade, require_work=True)
        # Nenhuma equação sem incógnitas ("0 = 3" entregaria o SI de bandeja).
        if any(all(x == 0 for x in row[:n]) for row in m):
            continue
        return m, kind
    raise RuntimeError("não achei um sistema dentro dos limites")  # pragma: no cover


def _inverse_exercise(rng: random.Random, dificuldade: int) -> Rows:
    n = {1: 2, 2: 3, 3: 3}[dificuldade]
    if dificuldade >= 2 and rng.random() < 0.25:  # às vezes não é invertível
        pivots = sorted(rng.sample(range(n), n - 1))
        return _scramble(rng, _rref_form(rng, n, n, pivots), dificuldade, require_work=True)
    d = [[Fraction(int(i == j)) for j in range(n)] for i in range(n)]
    if dificuldade == 3:
        d[n - 1][n - 1] = Fraction(2)  # det ±2: a inversa tem frações
    return _scramble(rng, d, dificuldade, require_work=True)


# ---------- LaTeX ----------


def _tex(x: Fraction) -> str:
    if x.denominator == 1:
        return str(x.numerator)
    sign = "-" if x < 0 else ""
    return rf"{sign}\frac{{{abs(x.numerator)}}}{{{x.denominator}}}"


def _bmatrix(m: Rows) -> str:
    body = r" \\ ".join(" & ".join(_tex(x) for x in row) for row in m)
    return rf"$$\begin{{bmatrix}} {body} \end{{bmatrix}}$$"


def variable_names(n: int) -> list[str]:
    return ["x", "y", "z", "w"][:n] if n <= 4 else [f"x_{i + 1}" for i in range(n)]


def _cases(m: Rows, names: list[str]) -> str:
    lines = []
    for row in m:
        terms = []
        for coef, name in zip(row[:-1], names, strict=True):
            if coef == 0:
                continue
            mag = "" if abs(coef) == 1 else _tex(abs(coef))
            sign = "-" if coef < 0 else "+"
            terms.append((sign, f"{mag}{name}"))
        if not terms:
            lhs = "0"
        else:
            first_sign, first = terms[0]
            lhs = ("-" if first_sign == "-" else "") + first
            lhs += "".join(f" {s} {t}" for s, t in terms[1:])
        lines.append(f"{lhs} = {_tex(row[-1])}")
    return r"$$\begin{cases} " + r" \\ ".join(lines) + r" \end{cases}$$"


def generate(concept: str, dificuldade: int, seed: int) -> GeneratedExercise:
    """Exercício gerado para ``concept``; o mesmo trio (conceito, dificuldade, semente)
    sempre gera o mesmo exercício."""
    op = GENERATED_OPS.get(concept)
    if op is None:
        raise UnknownConcept(f"não há gerador para o conceito {concept!r}")
    if dificuldade not in BOUND:
        raise ValueError("a dificuldade vai de 1 a 3")
    rng = random.Random(f"{concept}:{dificuldade}:{seed}")
    enunciado: dict[str, Any] = {"op": op}
    if op in SPACE_BUILDERS:
        enunciado_md, enunciado = SPACE_BUILDERS[op](rng, dificuldade, concept)
        return GeneratedExercise(
            id=f"gen-{concept}-d{dificuldade}-{seed}",
            concept_slug=concept,
            dificuldade=dificuldade,
            seed=seed,
            enunciado_md=enunciado_md,
            enunciado=enunciado,
            resposta=answer_key(enunciado),
        )
    if op in ("escalonamento", "rref", "posto"):
        m = _matrix_exercise(rng, dificuldade)
        body = _bmatrix(m)
        enunciado["matrix"] = Matrix(tuple(tuple(r) for r in m)).to_json()
    elif op in ("classificacao", "solucao"):
        m, _ = _system(rng, dificuldade, homogeneous=concept == "sistemas-homogeneos")
        names = variable_names(len(m[0]) - 1)
        body = _cases(m, names)
        enunciado["matrix"] = Matrix(tuple(tuple(r) for r in m), 1).to_json()
        enunciado["variables"] = names
    else:
        m = _inverse_exercise(rng, dificuldade)
        body = _bmatrix(m)
        enunciado["matrix"] = Matrix(tuple(tuple(r) for r in m)).to_json()
    return GeneratedExercise(
        id=f"gen-{concept}-d{dificuldade}-{seed}",
        concept_slug=concept,
        dificuldade=dificuldade,
        seed=seed,
        enunciado_md=f"{PROMPTS[op]}\n\n{body}",
        enunciado=enunciado,
        resposta=answer_key(enunciado),
    )
