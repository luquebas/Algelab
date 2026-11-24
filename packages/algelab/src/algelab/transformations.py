"""Transformações lineares de ℝⁿ em ℝᵐ dadas pela matriz ``[T]`` nas bases canônicas
(``T(x) = [T]·x``, aula 17): núcleo e imagem (aula 15), matriz em relação a bases
quaisquer e mudança de base (aula 16) e composição (aula 17).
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
from algelab.matrix import Matrix, Scalar, to_fraction
from algelab.product import multiply
from algelab.rank import rank
from algelab.rref import rref
from algelab.steps import Step
from algelab.systems import solve


def bmatrix(m: Matrix) -> str:
    rows = " \\\\ ".join(" & ".join(tex(x) for x in row) for row in m.rows)
    return f"\\begin{{bmatrix}} {rows} \\end{{bmatrix}}"


def variables(n: int) -> list[str]:
    """``x, y, z, w`` até 4 variáveis; ``x_1, …, x_n`` acima disso."""
    return ["x", "y", "z", "w"][:n] if n <= 4 else [f"x_{{{i + 1}}}" for i in range(n)]


def formula(m: Matrix, label: str = "T") -> str:
    """``T(x, y) = (x + 2y, -x, y)`` a partir de ``[T]``."""
    xs = variables(m.ncols)
    coords = ", ".join(combination(row, xs) for row in m.rows)
    return f"{label}({', '.join(xs)}) = ({coords})"


def _plain(m: Matrix) -> None:
    if m.aug != 0:
        raise ValueError("a matriz de T não pode ser aumentada (tire o '|')")


def _columns(m: Matrix) -> list[Vector]:
    return [tuple(m[i, j] for i in range(m.nrows)) for j in range(m.ncols)]


# ---------- núcleo e imagem (aula 15) ----------


@dataclass(frozen=True, slots=True)
class KernelImageResult:
    matrix_t: Matrix
    kernel_basis: tuple[Vector, ...]
    image_basis: tuple[Vector, ...]
    image_columns: tuple[int, ...]  # colunas de [T] (= T(eⱼ)) que formam a base da imagem
    stages: tuple[Stage, ...]
    conclusion: str

    @property
    def steps(self) -> tuple[Step, ...]:
        return all_steps(self.stages)

    @property
    def dim_kernel(self) -> int:
        return len(self.kernel_basis)

    @property
    def dim_image(self) -> int:
        return len(self.image_basis)

    @property
    def injective(self) -> bool:
        return self.dim_kernel == 0

    @property
    def surjective(self) -> bool:
        return self.dim_image == self.matrix_t.nrows


def kernel_image(t: Matrix) -> KernelImageResult:
    """``Ker T``: soluções de ``[T]x = 0``. ``Im T = ger(T(e₁), …, T(eₙ))`` (Teorema 4):
    as colunas de ``[T]`` com pivô formam uma base da imagem. Um escalonamento só."""
    _plain(t)
    m, n = t.nrows, t.ncols
    start = t.augment(Matrix.from_rows([[0] for _ in range(m)]))
    result = solve(start)
    sol = result.solution
    assert sol is not None  # homogêneo
    kernel = sol.directions
    cols = tuple(c for _, c in result.reduced.pivots if c < n)
    image = tuple(_columns(t)[c] for c in cols)
    xs = variables(n)
    stage = Stage(
        "Escalone [T] com uma coluna nula",
        f"$T$ é dada por ${formula(t)}$, ou seja, $[T] = {bmatrix(t)}$. "
        f"**Núcleo:** $\\operatorname{{Ker}} T$ são as soluções do sistema homogêneo "
        f"$[T]\\,({', '.join(xs)}) = 0$. **Imagem:** pelo Teorema 4, "
        f"$\\operatorname{{Im}} T = \\operatorname{{ger}}(T(e_1), \\dots, T(e_{{{n}}}))$, "
        "e $T(e_j)$ é a coluna $j$ de $[T]$; as colunas **com pivô** formam uma base. "
        "O mesmo escalonamento responde às duas perguntas.",
        start,
        result.steps,
    )
    if kernel:
        free = ", ".join(xs[f] for f in sol.free_vars)
        kpart = (
            f"**Núcleo:** variáveis livres ${free}$; uma base é "
            f"$\\{{{', '.join(vec(v) for v in kernel)}\\}}$, logo "
            f"$\\dim \\operatorname{{Ker}} T = {len(kernel)}$."
        )
    else:
        kpart = (
            "**Núcleo:** sem variáveis livres, só a solução trivial: "
            "$\\operatorname{Ker} T = \\{0\\}$ e $\\dim \\operatorname{Ker} T = 0$."
        )
    if image:
        ipart = (
            f"**Imagem:** colunas com pivô ${', '.join(f'T(e_{{{c + 1}}})' for c in cols)}$; "
            f"uma base é $\\{{{', '.join(vec(v) for v in image)}\\}}$, logo "
            f"$\\dim \\operatorname{{Im}} T = {len(image)}$."
        )
    else:
        ipart = (
            "**Imagem:** $T$ é nula, $\\operatorname{Im} T = \\{0\\}$ e "
            "$\\dim \\operatorname{Im} T = 0$."
        )
    check = (
        f"**Teorema do Núcleo e da Imagem:** $\\dim \\operatorname{{Ker}} T + "
        f"\\dim \\operatorname{{Im}} T = {len(kernel)} + {len(image)} = {n} = "
        f"\\dim \\mathbb{{R}}^{{{n}}}$."
    )
    inj = (
        "é **injetora** ($\\operatorname{Ker} T = \\{0\\}$)" if not kernel else "**não** é injetora"
    )
    sur = (
        f"é **sobrejetora** ($\\operatorname{{Im}} T = \\mathbb{{R}}^{{{m}}}$)"
        if len(image) == m
        else "**não** é sobrejetora"
    )
    conclusion = " ".join([kpart, ipart, check, f"$T$ {inj} e {sur}."])
    return KernelImageResult(t, kernel, image, cols, (stage,), conclusion)


# ---------- matriz de T em relação a bases (aula 16) ----------


@dataclass(frozen=True, slots=True)
class TransformationMatrixResult:
    matrix_t: Matrix
    from_basis: tuple[Vector, ...]
    to_basis: tuple[Vector, ...]
    images: tuple[Vector, ...]  # T(v₁), …, T(vₙ) nas coordenadas canônicas
    matrix: Matrix  # [T] de B_p para B_c
    stages: tuple[Stage, ...]
    conclusion: str

    @property
    def steps(self) -> tuple[Step, ...]:
        return all_steps(self.stages)


def _canonical(k: int) -> tuple[Vector, ...]:
    return tuple(tuple(Fraction(int(i == j)) for i in range(k)) for j in range(k))


def _basis(vectors: Sequence[Sequence[Scalar]] | None, k: int, what: str) -> tuple[Vector, ...]:
    if vectors is None:
        return _canonical(k)
    vs = tuple(tuple(to_fraction(x) for x in v) for v in vectors)
    check_vectors(vs, f"os vetores da {what}")
    if len(vs) != k or len(vs[0]) != k:
        raise ValueError(f"a {what} precisa ter {k} vetores com {k} coordenadas")
    if rank(column_matrix(vs)).rank != k:
        raise ValueError(f"os vetores da {what} são LD: não formam uma base")
    return vs


def transformation_matrix(
    t: Matrix,
    from_basis: Sequence[Sequence[Scalar]] | None = None,
    to_basis: Sequence[Sequence[Scalar]] | None = None,
    *,
    label: str = "T",
) -> TransformationMatrixResult:
    """``[T]^{B_p}_{B_c}``: a coluna ``j`` é ``[T(v_j)]_{B_c}``, as coordenadas de
    ``T(v_j)`` na base de chegada. Bases omitidas são as canônicas.

    1. ``T(v_j) = [T]·v_j`` (produto, um passo por entrada);
    2. escalona ``[w₁ ⋯ w_m | T(v₁) ⋯ T(vₙ)]`` até ``[I | [T]^{B_p}_{B_c}]``: resolve os
       n sistemas ``T(v_j) = α₁w₁ + ⋯ + α_m w_m`` de uma vez."""
    _plain(t)
    m, n = t.nrows, t.ncols
    bp = _basis(from_basis, n, "base de partida")
    bc = _basis(to_basis, m, "base de chegada")
    stages: list[Stage] = []
    p = column_matrix(bp)
    vs = ", ".join(f"{name('v', j)} = {vec(v)}" for j, v in enumerate(bp))
    ws = ", ".join(f"{name('w', i)} = {vec(w)}" for i, w in enumerate(bc))
    if from_basis is None:
        images = tuple(_columns(t))
    else:
        prod = multiply(t, p, left=f"[{label}]", right="P")
        images = tuple(_columns(prod.matrix))
        stages.append(
            Stage(
                f"Calcule as imagens {label}(v_j)",
                f"Base de partida: ${vs}$. Como ${label}(x) = [{label}]\\,x$, as imagens são as "
                f"colunas de $[{label}]\\,P$, onde $P$ tem os $v_j$ nas colunas. Cada passo "
                "calcula uma entrada: linha de $[" + label + "]$ vezes coluna de $P$.",
                prod.matrix,
                prod.steps,
                (t, p),
            )
        )
    start = column_matrix(bc, images)
    reduced = rref(start, only_coefficients=True)
    result = reduced.matrix.augmented_part()
    imgs = ", ".join(f"{label}({name('v', j)}) = {vec(v)}" for j, v in enumerate(images))
    canon_to = (
        " A base de chegada é a canônica: a matriz já está na forma $[I \\mid \\cdot]$ e as "
        "coordenadas são as próprias entradas."
        if to_basis is None
        else ""
    )
    stages.append(
        Stage(
            "Coordenadas na base de chegada",
            f"Base de chegada: ${ws}$. Para cada $j$ procuramos "
            f"$\\alpha_1, \\dots, \\alpha_{{{m}}}$ "
            f"com ${label}(v_j) = \\alpha_1 w_1 + \\dots + \\alpha_{{{m}}} w_{{{m}}}$. São {n} "
            f"sistemas com a mesma matriz de coeficientes, então escalonamos "
            f"$[\\,w_1 \\cdots w_{{{m}}} \\mid {label}(v_1) \\cdots {label}(v_{{{n}}})\\,]$ "
            f"até $[\\,I \\mid \\cdot\\,]$: a parte da direita é a resposta. "
            f"Aqui ${imgs}$.{canon_to}",
            start,
            reduced.steps,
        )
    )
    cols = "; ".join(
        f"$[{label}({name('v', j)})]_{{\\mathcal{{B}}_c}} = {vec(c)}$"
        for j, c in enumerate(_columns(result))
    )
    conclusion = (
        f"{cols}. Logo $[{label}]^{{\\mathcal{{B}}_p}}_{{\\mathcal{{B}}_c}} = {bmatrix(result)}$: "
        f"a coluna $j$ são as coordenadas de ${label}(v_j)$ na base de chegada, e "
        f"$[{label}(v)]_{{\\mathcal{{B}}_c}} = "
        f"[{label}]^{{\\mathcal{{B}}_p}}_{{\\mathcal{{B}}_c}}\\,[v]_{{\\mathcal{{B}}_p}}$."
    )
    return TransformationMatrixResult(t, bp, bc, images, result, tuple(stages), conclusion)


def change_of_basis(
    from_basis: Sequence[Sequence[Scalar]], to_basis: Sequence[Sequence[Scalar]] | None = None
) -> TransformationMatrixResult:
    """Matriz de mudança de base ``[I]^{B_p}_{B_c}``: é a matriz da identidade."""
    n = len(from_basis[0]) if from_basis and from_basis[0] else 0
    if n == 0:
        raise ValueError("informe os vetores da base de partida")
    return transformation_matrix(Matrix.identity(n), from_basis, to_basis, label="I")


# ---------- composição (aula 17) ----------


@dataclass(frozen=True, slots=True)
class CompositionResult:
    s: Matrix
    t: Matrix
    matrix: Matrix  # [S∘T] = [S][T]
    stages: tuple[Stage, ...]
    conclusion: str

    @property
    def steps(self) -> tuple[Step, ...]:
        return all_steps(self.stages)


def compose(s: Matrix, t: Matrix) -> CompositionResult:
    """``[S∘T] = [S]·[T]``: aplica-se primeiro ``T``, e ``[T]`` fica à direita."""
    _plain(s)
    _plain(t)
    if s.ncols != t.nrows:
        raise ValueError(
            f"S∘T só existe se a chegada de T for a partida de S: T vai para "
            f"ℝ^{t.nrows}, mas S parte de ℝ^{s.ncols}"
        )
    prod = multiply(s, t, left="[S]", right="[T]")
    stage = Stage(
        "Multiplique [S]·[T]",
        f"$T: \\mathbb{{R}}^{{{t.ncols}}} \\to \\mathbb{{R}}^{{{t.nrows}}}$, ${formula(t)}$, e "
        f"$S: \\mathbb{{R}}^{{{s.ncols}}} \\to \\mathbb{{R}}^{{{s.nrows}}}$, "
        f"${formula(s, 'S')}$. A matriz da composição é o produto "
        "$[S \\circ T] = [S]\\,[T]$: em $S \\circ T$ aplica-se **primeiro $T$**, por isso "
        "$[T]$ fica à **direita**. Cada passo calcula uma entrada: linha $i$ de $[S]$ vezes "
        "coluna $j$ de $[T]$.",
        prod.matrix,
        prod.steps,
        (s, t),
    )
    conclusion = (
        f"$[S \\circ T] = {bmatrix(s)}{bmatrix(t)} = {bmatrix(prod.matrix)}$, logo "
        f"${formula(prod.matrix, '(S \\circ T)')}$."
    )
    return CompositionResult(s, t, prod.matrix, (stage,), conclusion)
