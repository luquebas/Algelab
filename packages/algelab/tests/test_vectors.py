"""Combinação linear (aula 10), LI/LD (aula 11) e base e dimensão (aula 13)."""

from fractions import Fraction

import pytest
import sympy
from hypothesis import given, settings
from hypothesis import strategies as st

from algelab import Matrix, extract_basis, independence, linear_combination, rank, replay
from algelab.explain import column_matrix

F = Fraction


def fr(*xs: int | Fraction) -> tuple[Fraction, ...]:
    return tuple(F(x) for x in xs)


# ---------- exemplos das aulas ----------


def test_aula10_exemplo1_combinacao_unica() -> None:
    r = linear_combination([[1, 1, 1], [1, 1, 0], [1, 0, 0]], [2, 3, -4])
    assert r.is_combination and r.unique
    assert r.coefficients == fr(-4, 7, -1)
    assert "w = -4v_{1} + 7v_{2} - v_{3}" in r.conclusion


def test_aula10_exemplo2_nao_e_combinacao() -> None:
    r = linear_combination([[1, 2, -3], [2, -1, -4], [1, 7, -5]], [2, 3, -5])
    assert not r.is_combination and r.coefficients is None
    assert "impossível" in r.conclusion


def test_aula10_exemplo3_mais_de_uma_maneira() -> None:
    vs = [[1, 2, 3], [-2, -3, -4], [4, 1, -2]]
    r = linear_combination(vs, [5, 3, 1])
    assert r.is_combination and not r.unique
    assert r.coefficients == fr(-9, -7, 0)  # a 2ª maneira listada na aula
    assert r.solution is not None
    # As outras maneiras da aula também são soluções: (-19, -14, -1) e (1, 0, 1).
    assert r.solution.evaluate([-1]) == fr(-19, -14, -1)
    assert r.solution.evaluate([1]) == fr(1, 0, 1)


def test_aula11_exemplo1_ld() -> None:
    r = independence([[1, -2, 3], [5, 6, -1], [3, 2, 1]])
    assert not r.independent and r.rank == 2
    assert r.relation == fr(F(-1, 2), F(-1, 2), 1)
    assert r.dependent == 2
    assert "v_{3} = \\frac{1}{2}v_{1} + \\frac{1}{2}v_{2}" in r.conclusion


def test_aula11_li_e_mais_vetores_que_coordenadas() -> None:
    assert independence([[1, 0, 0], [1, 1, 0], [1, 1, 1]]).independent
    r = independence([[1, 2], [3, 5], [-1, 3]])  # lista 3, 5(b): 3 vetores em ℝ²
    assert not r.independent
    assert "k > n" in r.stages[0].text


def test_aula13_extrai_e_completa_base() -> None:
    # Aula 13, completando bases: {(1,0,0), (1,1,0)} é LI e se completa com um eᵢ.
    r = extract_basis([[1, 0, 0], [1, 1, 0], [2, 1, 0]])
    assert r.basis == (0, 1) and r.dimension == 2
    assert r.redundant == ((2, (F(1), F(1))),)  # v3 = v1 + v2
    assert r.completion == (2,)  # e3
    assert "v_{3} = v_{1} + v_{2}" in r.conclusion


def test_vetores_nulos_tem_dimensao_zero() -> None:
    r = extract_basis([[0, 0], [0, 0]])
    assert r.dimension == 0 and r.completion == (0, 1)
    assert "dimensão $0$" in r.conclusion


def test_entradas_invalidas() -> None:
    with pytest.raises(ValueError):
        linear_combination([], [1])
    with pytest.raises(ValueError):
        linear_combination([[1, 2], [1]], [1, 2])
    with pytest.raises(ValueError):
        linear_combination([[1, 2]], [1, 2, 3])


# ---------- propriedades e SymPy ----------

settings.register_profile("vetores", max_examples=150, deadline=None)

entries = st.one_of(st.just(F(0)), st.builds(F, st.integers(-4, 4), st.integers(1, 3)))


@st.composite
def vector_sets(draw: st.DrawFn) -> tuple[list[list[Fraction]], int]:
    n = draw(st.integers(1, 4))
    k = draw(st.integers(1, 5))
    vs = draw(st.lists(st.lists(entries, min_size=n, max_size=n), min_size=k, max_size=k))
    return vs, n


def _sympy_rank(vs: list[list[Fraction]]) -> int:
    return int(
        sympy.Matrix([[sympy.Rational(x.numerator, x.denominator) for x in v] for v in vs]).rank()
    )


def _combine(coeffs: tuple[Fraction, ...], vs: list[list[Fraction]]) -> tuple[Fraction, ...]:
    return tuple(
        sum((c * v[i] for c, v in zip(coeffs, vs, strict=True)), F(0)) for i in range(len(vs[0]))
    )


@settings(max_examples=150, deadline=None)
@given(vector_sets(), st.data())
def test_combinacao_confere_com_sympy(
    data: tuple[list[list[Fraction]], int], d: st.DataObject
) -> None:
    vs, n = data
    w = d.draw(st.lists(entries, min_size=n, max_size=n))
    r = linear_combination(vs, w)
    assert r.is_combination == (_sympy_rank(vs) == _sympy_rank([*vs, w]))
    if r.coefficients is not None:
        assert _combine(r.coefficients, vs) == tuple(w)
    start = r.stages[0].start
    assert replay(start, r.steps) == r.matrix


@settings(max_examples=150, deadline=None)
@given(vector_sets())
def test_independencia_confere_com_sympy(data: tuple[list[list[Fraction]], int]) -> None:
    vs, n = data
    r = independence(vs)
    assert r.independent == (_sympy_rank(vs) == len(vs))
    assert r.rank == _sympy_rank(vs)
    if r.relation is not None:
        assert any(c != 0 for c in r.relation)
        assert _combine(r.relation, vs) == (0,) * n


@settings(max_examples=150, deadline=None)
@given(vector_sets())
def test_base_extraida_e_completada(data: tuple[list[list[Fraction]], int]) -> None:
    vs, n = data
    r = extract_basis(vs)
    assert r.dimension == _sympy_rank(vs)
    basis = [vs[i] for i in r.basis]
    if basis:
        assert independence(basis).independent
    for j, coeffs in r.redundant:
        assert _combine(coeffs, basis) == tuple(vs[j]) if basis else all(x == 0 for x in vs[j])
    canonical = [[F(int(i == e)) for i in range(n)] for e in r.completion]
    full = [*basis, *canonical]
    assert len(full) == n
    assert rank(column_matrix([tuple(v) for v in full])).rank == n


def test_column_matrix() -> None:
    m = column_matrix([(F(1), F(2)), (F(3), F(4))], [(F(5), F(6))])
    assert m == Matrix.from_rows([[1, 3, 5], [2, 4, 6]], aug=1)
