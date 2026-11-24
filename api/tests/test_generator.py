"""Gerador de exercícios: determinismo, limites e gabarito coerente com a correção."""

from fractions import Fraction

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from algelab import Matrix, is_echelon
from app.services.generator import BOUND, GENERATED_OPS, UnknownConcept, generate
from app.services.generator_spaces import SPACE_CONCEPT_OPS
from app.services.grading import grade
from app.services.latex_math import find_matrices, parse_cases

concepts = st.sampled_from(sorted(GENERATED_OPS))
levels = st.integers(1, 3)
seeds = st.integers(0, 2**31 - 1)


@settings(max_examples=60, deadline=None)
@given(concepts, levels, seeds)
def test_gabarito_sempre_corrige_como_certo(concept: str, dificuldade: int, seed: int) -> None:
    ex = generate(concept, dificuldade, seed)
    result = grade(ex.enunciado, ex.resposta)
    assert result.correto, (ex.id, result.feedback)


@settings(max_examples=60, deadline=None)
@given(concepts, levels, seeds)
def test_entradas_inteiras_pequenas_e_trabalho_a_fazer(
    concept: str, dificuldade: int, seed: int
) -> None:
    ex = generate(concept, dificuldade, seed)
    m = Matrix.from_json(ex.enunciado["matrix"])
    # Em "matriz-canonica" a matriz é o gabarito: a contração de fator 1/2 é legítima.
    integer = ex.enunciado["op"] != "matriz-canonica"
    assert all(
        (x.denominator == 1 or not integer) and abs(x) <= BOUND[dificuldade]
        for r in m.rows
        for x in r
    )
    if ex.enunciado["op"] in ("escalonamento", "rref"):
        assert not is_echelon(m)  # não pode vir pronta


@settings(max_examples=40, deadline=None)
@given(concepts, levels, seeds)
def test_latex_do_enunciado_reproduz_a_matriz(concept: str, dificuldade: int, seed: int) -> None:
    ex = generate(concept, dificuldade, seed)
    if concept in SPACE_CONCEPT_OPS:
        return  # vetores e fórmulas no enunciado (ver test_grading_spaces.py)
    m = Matrix.from_json(ex.enunciado["matrix"])
    if m.aug:
        system = parse_cases(ex.enunciado_md)
        assert system is not None
        assert list(system.variables) == ex.enunciado["variables"]
        assert system.matrix == m  # o gerador garante que toda incógnita aparece
    else:
        assert find_matrices(ex.enunciado_md) == [m]


@settings(max_examples=30, deadline=None)
@given(levels, seeds)
def test_homogeneo_tem_b_nulo(dificuldade: int, seed: int) -> None:
    ex = generate("sistemas-homogeneos", dificuldade, seed)
    m = Matrix.from_json(ex.enunciado["matrix"])
    assert all(b == 0 for (b,) in m.augmented_part().rows)
    assert ex.resposta["kind"] in ("SPD", "SPI")


def test_deterministico_pela_semente() -> None:
    a, b = generate("rref", 2, 42), generate("rref", 2, 42)
    assert a == b
    assert a.id == "gen-rref-d2-42"
    assert generate("rref", 2, 43).enunciado != a.enunciado


@pytest.mark.parametrize(
    ("concept", "shape"),
    [("rref", [(2, 3), (3, 4), (4, 5)]), ("matriz-inversa", [(2, 2), (3, 3), (3, 3)])],
)
def test_tamanho_cresce_com_a_dificuldade(concept: str, shape: list[tuple[int, int]]) -> None:
    for dificuldade, expected in zip((1, 2, 3), shape, strict=True):
        m = Matrix.from_json(generate(concept, dificuldade, 7).enunciado["matrix"])
        assert (m.nrows, m.ncols) == expected


def test_classificacao_cobre_os_tres_tipos() -> None:
    kinds = {generate("teorema-do-posto", 2, s).resposta["kind"] for s in range(60)}
    assert kinds == {"SPD", "SPI", "SI"}


def test_inversa_dificil_tem_fracoes_e_as_vezes_nao_existe() -> None:
    keys = [generate("matriz-inversa", 3, s).resposta for s in range(40)]
    assert any(not k["invertible"] for k in keys)
    fracs = [Fraction(x) for k in keys if k["invertible"] for r in k["inverse"]["rows"] for x in r]
    assert any(f.denominator > 1 for f in fracs)


def test_conceito_sem_gerador_e_dificuldade_invalida() -> None:
    with pytest.raises(UnknownConcept):
        generate("espacos-vetoriais", 1, 0)
    with pytest.raises(ValueError, match="dificuldade"):
        generate("rref", 4, 0)
