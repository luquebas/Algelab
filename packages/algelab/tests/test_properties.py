"""Propriedades (Hypothesis) e comparação com SymPy e NumPy."""

import json
from fractions import Fraction

import numpy as np
import sympy
from hypothesis import given, settings
from hypothesis import strategies as st

from algelab import (
    Matrix,
    Step,
    SystemKind,
    add,
    gauss,
    inverse,
    is_echelon,
    is_rref,
    rank,
    replay,
    rref,
    scale,
    solve,
    swap,
)

settings.register_profile("algelab", max_examples=150, deadline=None)
settings.load_profile("algelab")

# Muitos zeros para gerar matrizes de posto incompleto e permutações.
entries = st.one_of(
    st.just(Fraction(0)),
    st.builds(Fraction, st.integers(-4, 4), st.integers(1, 3)),
)


@st.composite
def matrices(
    draw: st.DrawFn, max_rows: int = 4, max_cols: int = 5, aug: int = 0, square: bool = False
) -> Matrix:
    m = draw(st.integers(1, max_rows))
    n = m if square else draw(st.integers(aug + 1, max_cols + aug))
    rows = draw(st.lists(st.lists(entries, min_size=n, max_size=n), min_size=m, max_size=m))
    return Matrix(tuple(tuple(r) for r in rows), aug)


@st.composite
def row_ops(draw: st.DrawFn, m: Matrix) -> Matrix:
    """Aplica operações elementares aleatórias (todas invertíveis)."""
    for _ in range(draw(st.integers(0, 5))):
        kind = "scale" if m.nrows == 1 else draw(st.sampled_from(["swap", "scale", "add"]))
        i = draw(st.integers(0, m.nrows - 1))
        if kind != "scale":
            j = draw(st.integers(0, m.nrows - 2))
            j += j >= i  # j ≠ i
        beta = draw(entries.filter(lambda x: x != 0))
        if kind == "swap":
            m = swap(m, i, j).matrix
        elif kind == "scale":
            m = scale(m, i, beta).matrix
        else:
            m = add(m, i, j, beta).matrix
    return m


def to_sympy(m: Matrix) -> sympy.Matrix:
    return sympy.Matrix([[sympy.Rational(x.numerator, x.denominator) for x in r] for r in m.rows])


def from_sympy(s: sympy.Matrix) -> Matrix:
    return Matrix.from_rows([[str(s[i, j]) for j in range(s.cols)] for i in range(s.rows)])


# ---------- propriedades ----------


@given(matrices())
def test_gauss_gives_echelon_and_replay_reproduces(m: Matrix) -> None:
    result = gauss(m)
    assert is_echelon(result.matrix)
    assert replay(m, result.steps) == result.matrix
    current = m
    for step in result.steps:
        current = replay(current, [step])
        assert current == step.matrix


@given(matrices())
def test_rref_is_reduced_and_idempotent(m: Matrix) -> None:
    r = rref(m).matrix
    assert is_rref(r)
    assert rref(r).matrix == r
    assert rref(r).steps == ()


@given(st.data())
def test_rref_is_unique_under_row_operations(data: st.DataObject) -> None:
    m = data.draw(matrices())
    equivalent = data.draw(row_ops(m))
    assert rref(equivalent).matrix == rref(m).matrix


@given(matrices())
def test_rank_of_transpose(m: Matrix) -> None:
    assert rank(m).rank == rank(m.transpose()).rank


@given(matrices(max_rows=4, square=True))
def test_inverse_product_is_identity(a: Matrix) -> None:
    result = inverse(a)
    if result.inverse is None:
        assert rank(a).rank < a.nrows
    else:
        identity = Matrix.identity(a.nrows)
        assert a @ result.inverse == identity
        assert result.inverse @ a == identity
        assert replay(a.augment(identity), result.steps) == result.augmented


@given(matrices(max_rows=4, max_cols=4, aug=1))
def test_parametric_solution_satisfies_system(m: Matrix) -> None:
    result = solve(m)
    c = result.classification
    a, b = m.coefficients(), m.augmented_part()
    if c.kind is SystemKind.SI:
        assert result.solution is None
        return
    s = result.solution
    assert s is not None
    assert len(s.directions) == c.n_free == c.n_vars - c.rank_a
    column = Matrix.from_rows([[x] for x in s.particular])
    assert a @ column == b
    zero = Matrix.from_rows([[0]] * m.nrows)
    for d in s.directions:
        assert a @ Matrix.from_rows([[x] for x in d]) == zero


@given(matrices(aug=1))
def test_steps_json_round_trip(m: Matrix) -> None:
    for step in rref(m).steps:
        assert Step.from_dict(json.loads(json.dumps(step.to_dict()))) == step


# ---------- comparação com SymPy e NumPy ----------


@given(matrices())
def test_rref_matches_sympy(m: Matrix) -> None:
    reduced, pivots = to_sympy(m).rref()
    result = rref(m)
    assert result.matrix == from_sympy(reduced)
    assert tuple(c for _, c in result.pivots) == pivots


@given(matrices())
def test_rank_matches_sympy_and_numpy(m: Matrix) -> None:
    r = rank(m).rank
    assert r == to_sympy(m).rank()
    as_float = np.array([[float(x) for x in row] for row in m.rows])
    assert r == np.linalg.matrix_rank(as_float)


@given(matrices(square=True))
def test_inverse_matches_sympy(a: Matrix) -> None:
    s = to_sympy(a)
    result = inverse(a)
    if s.det() == 0:
        assert result.inverse is None
    else:
        assert result.inverse == from_sympy(s.inv())


@given(matrices(max_rows=4, max_cols=4, aug=1))
def test_classification_matches_sympy(m: Matrix) -> None:
    s = to_sympy(m)
    n = m.ncoef
    rank_a, rank_m = s[:, :n].rank(), s.rank()
    expected = (
        SystemKind.SI if rank_a != rank_m else SystemKind.SPD if rank_a == n else SystemKind.SPI
    )
    assert solve(m).classification.kind is expected
