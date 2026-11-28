"""Produto passo a passo, núcleo e imagem (aula 15), matriz de T e mudança de base
(aula 16) e composição (aula 17)."""

import json
from fractions import Fraction

import numpy as np
import pytest
import sympy
from hypothesis import given, settings
from hypothesis import strategies as st

from algelab import (
    Matrix,
    Step,
    apply,
    change_of_basis,
    compose,
    kernel_image,
    multiply,
    replay,
    transformation_matrix,
)
from algelab.transformations import formula

F = Fraction
M = Matrix.from_rows


def fr(*xs: int | Fraction) -> tuple[Fraction, ...]:
    return tuple(F(x) for x in xs)


def cols(a: Matrix) -> list[list[Fraction]]:
    """Colunas de a, como listas (os vetores de uma base)."""
    return [list(c) for c in zip(*a.rows, strict=True)]


# ---------- produto ----------


def test_produto_um_passo_por_entrada() -> None:
    s, t = M([[1, 3], [2, 5], [7, 9]]), M([[1, 1], [1, -1]])
    r = multiply(s, t, left="[S]", right="[T]")
    assert r.matrix == M([[4, -2], [7, -3], [16, -2]])
    assert [st.entry for st in r.steps] == [(i, j) for i in range(3) for j in range(2)]
    assert r.steps[3].note == "c22 = 2 × 1 + 5 × (-1) = -3 (linha 2 de [S] vezes coluna 2 de [T])"
    assert all(st.op == "product" and not st.is_row_op for st in r.steps)


def test_passo_de_produto_valida_e_vai_para_json() -> None:
    step = multiply(M([[1, 2]]), M([[3], [4]])).steps[0]
    assert Step.from_dict(json.loads(json.dumps(step.to_dict()))) == step
    with pytest.raises(ValueError):
        Step("product", (0,), F(99), None, step.matrix, "", (0, 0))  # valor errado
    with pytest.raises(ValueError):
        Step("product", (0,), F(11), None, step.matrix, "", None)  # sem entrada
    with pytest.raises(ValueError):
        Step("add", (0, 1), F(1), None, M([[1], [2]]), "", (0, 0))  # entry só em product
    with pytest.raises(ValueError):
        apply(step.matrix, step)  # produto não é operação com linhas
    with pytest.raises(ValueError):
        replay(step.matrix, [step])


def test_produto_dimensoes_incompativeis() -> None:
    with pytest.raises(ValueError):
        multiply(M([[1, 2]]), M([[1, 2]]))


# ---------- núcleo e imagem (aula 15) ----------


@pytest.mark.parametrize(
    ("t", "ker", "img"),
    [
        (M([[1, 1]]), [(-1, 1)], [(1,)]),  # Ex. 1: T(x, y) = x + y
        (M([[1, 0, 0], [0, 2, 0], [0, 0, 0]]), [(0, 0, 1)], [(1, 0, 0), (0, 2, 0)]),  # Ex. 2
        (M([[1, 1], [1, -1]]), [], [(1, 1), (1, -1)]),  # Ex. 3: Ker T = {0}
        (M([[1, 1, 0], [0, 1, 1]]), [(1, -1, 1)], [(1, 0), (1, 1)]),  # Ex. 5
    ],
)
def test_aula15_exemplos(t: Matrix, ker: list[tuple[int, ...]], img: list[tuple[int, ...]]) -> None:
    r = kernel_image(t)
    assert r.kernel_basis == tuple(tuple(map(F, v)) for v in ker)
    assert r.image_basis == tuple(tuple(map(F, v)) for v in img)
    assert r.dim_kernel + r.dim_image == t.ncols
    assert r.injective == (not ker)


def test_formula_le_as_linhas_de_T() -> None:
    assert formula(M([[1, 2], [-1, 0], [0, 1]])) == "T(x, y) = (x + 2y, -x, y)"


# ---------- matriz de T e mudança de base (aula 16) ----------

T16 = M([[1, 2], [-1, 0], [0, 1]])  # T(x, y) = (x + 2y, -x, y)


def test_aula16_exemplo1_bases_quaisquer() -> None:
    r = transformation_matrix(T16, [[1, 2], [3, -1]], [[1, 0, 0], [1, 1, 0], [1, 1, 1]])
    assert r.images == (fr(5, -1, 2), fr(1, -3, -1))  # T(1, 2) e T(3, -1)
    assert r.matrix == M([[6, 4], [-3, -2], [2, -1]])
    assert [s.title for s in r.stages] == [
        "Calcule as imagens T(vⱼ)",
        "Coordenadas na base de chegada",
    ]
    assert {s.op for s in r.stages[0].steps} == {"product"}
    assert all(s.is_row_op for s in r.stages[1].steps)
    # Observação da aula: [T(-7, 7)]_Bc = [T]·[2, -3] = (0, 0, 7).
    assert r.matrix @ M([[2], [-3]]) == M([[0], [0], [7]])


def test_aula16_exemplo2_bases_canonicas() -> None:
    r = transformation_matrix(T16)
    assert r.matrix == T16
    assert len(r.stages) == 1 and r.steps == ()


def test_aula16_exemplo3_e_4_mudanca_de_base() -> None:
    r = change_of_basis([[-1, 2], [2, -1]], [[1, 0], [1, 1]])
    assert r.matrix == M([[-3, 3], [2, -1]])
    assert r.matrix @ M([[1], [3]]) == M([[6], [-1]])  # v = (5, -1) = 6w₁ - w₂
    assert "[I]^" in r.conclusion


def test_bases_invalidas() -> None:
    with pytest.raises(ValueError, match="LD"):
        transformation_matrix(T16, [[1, 2], [2, 4]])
    with pytest.raises(ValueError, match="2 vetores"):
        transformation_matrix(T16, [[1, 2]])
    with pytest.raises(ValueError, match="aumentada"):
        transformation_matrix(M([[1, 2]], aug=1))


# ---------- composição (aula 17) ----------


def test_aula17_exemplo_composicao() -> None:
    r = compose(M([[1, 3], [2, 5], [7, 9]]), M([[1, 1], [1, -1]]))
    assert r.matrix == M([[4, -2], [7, -3], [16, -2]])
    assert "(S \\circ T)(x, y) = (4x - 2y, 7x - 3y, 16x - 2y)" in r.conclusion


def test_aula17_exercicio2_expansao_e_cisalhamento() -> None:
    # T2 ∘ T1 com T1 = expansão de fator 2 e T2 = cisalhamento de razão 2.
    r = compose(M([[1, 2], [0, 1]]), M([[2, 0], [0, 2]]))
    assert r.matrix == M([[2, 4], [0, 2]])


def test_composicao_incompativel() -> None:
    with pytest.raises(ValueError, match="S∘T só existe"):
        compose(M([[1, 2, 3]]), M([[1, 2]]))


# ---------- propriedades, SymPy e NumPy ----------

entries = st.one_of(st.just(F(0)), st.builds(F, st.integers(-4, 4), st.integers(1, 3)))


@st.composite
def matrices(draw: st.DrawFn, m: int | None = None, n: int | None = None) -> Matrix:
    m = m or draw(st.integers(1, 4))
    n = n or draw(st.integers(1, 4))
    rows = draw(st.lists(st.lists(entries, min_size=n, max_size=n), min_size=m, max_size=m))
    return Matrix(tuple(tuple(r) for r in rows))


def _sym(m: Matrix) -> sympy.Matrix:
    return sympy.Matrix([[sympy.Rational(x.numerator, x.denominator) for x in r] for r in m.rows])


@settings(max_examples=150, deadline=None)
@given(matrices())
def test_nucleo_e_imagem_conferem_com_sympy(t: Matrix) -> None:
    r = kernel_image(t)
    assert r.dim_kernel == len(_sym(t).nullspace())
    assert r.dim_image == _sym(t).rank()
    for v in r.kernel_basis:
        assert t @ Matrix(tuple((x,) for x in v)) == Matrix(tuple((F(0),) for _ in range(t.nrows)))
    assert replay(r.stages[0].start, r.steps) == r.steps[-1].matrix if r.steps else True


@st.composite
def invertible(draw: st.DrawFn, n: int) -> Matrix:
    m = draw(matrices(n, n))
    return m if _sym(m).rank() == n else Matrix.identity(n)


@settings(max_examples=100, deadline=None)
@given(st.data())
def test_matriz_de_T_satisfaz_a_definicao(d: st.DataObject) -> None:
    m, n = d.draw(st.integers(1, 3)), d.draw(st.integers(1, 3))
    t = d.draw(matrices(m, n))
    p = d.draw(invertible(n))
    q = d.draw(invertible(m))

    r = transformation_matrix(t, cols(p), cols(q))
    # Coluna j: T(v_j) = Σᵢ a_ij w_i, ou seja, Q·[T]_B = [T]·P.
    assert q @ r.matrix == t @ p


@settings(max_examples=100, deadline=None)
@given(st.data())
def test_mudanca_de_base_ida_e_volta_da_identidade(d: st.DataObject) -> None:
    n = d.draw(st.integers(1, 3))

    b, c = cols(d.draw(invertible(n))), cols(d.draw(invertible(n)))
    assert change_of_basis(b, c).matrix @ change_of_basis(c, b).matrix == Matrix.identity(n)


@settings(max_examples=100, deadline=None)
@given(st.data())
def test_composicao_igual_ao_produto_do_numpy(d: st.DataObject) -> None:
    a, b, c = (d.draw(st.integers(1, 4)) for _ in range(3))
    s, t = d.draw(matrices(a, b)), d.draw(matrices(b, c))
    r = compose(s, t)
    expected = np.array(s.rows, dtype=float) @ np.array(t.rows, dtype=float)
    assert np.allclose(np.array(r.matrix.rows, dtype=float), expected)
    assert len(r.steps) == a * c
