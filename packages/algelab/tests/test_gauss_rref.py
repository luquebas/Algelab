from fractions import Fraction

import pytest

from algelab import Matrix, gauss, is_echelon, is_rref, jordan, rank, replay, rref

F = Fraction


def test_gauss_aula02_exemplo3_operacoes_da_aula() -> None:
    # Aula 02, exemplo 3: L2 → L2 - 3L1, L3 → L3 - 5L1, L3 → L3 - L2; termina em 0 = -3.
    m = Matrix.from_rows([[1, 2, -3, -1], [3, -1, 2, 7], [5, 3, -4, 2]], aug=1)
    result = gauss(m)
    assert [s.note.split(":")[0] for s in result.steps] == [
        "L2 → L2 - 3L1",
        "L3 → L3 - 5L1",
        "L3 → L3 - L2",
    ]
    assert result.matrix == Matrix.from_rows(
        [[1, 2, -3, -1], [0, -7, 11, 10], [0, 0, 0, -3]], aug=1
    )
    assert result.pivots == ((0, 0), (1, 1), (2, 3))


def test_gauss_aula03_exemplo1_com_permutacao() -> None:
    m = Matrix.from_rows([[1, 2, -4, -4, 5], [2, 4, 0, 0, 2], [2, 3, 2, 1, 5], [-1, 1, 3, 6, 5]])
    result = gauss(m)
    ops = [s.op for s in result.steps]
    assert ops == ["add", "add", "add", "swap", "add", "add"]
    assert result.steps[3].note.startswith("L2 ↔ L3")
    # Igual à resposta da aula a menos de L3 → (1/8)L3, que o Algoritmo 1 não exige.
    assert result.matrix == Matrix.from_rows(
        [[1, 2, -4, -4, 5], [0, -1, 10, 9, -5], [0, 0, 8, 8, -8], [0, 0, 0, 0, 24]]
    )
    assert is_echelon(result.matrix)


def test_gauss_matriz_ja_escalonada_nao_tem_passos() -> None:
    m = Matrix.from_rows([[2, 1, -2, 10], [0, 1, 10, -28]], aug=1)
    result = gauss(m)
    assert result.steps == ()
    assert result.matrix == m
    assert result.original == m


def test_gauss_matriz_nula() -> None:
    m = Matrix.from_rows([[0, 0], [0, 0]])
    assert gauss(m).pivots == ()


def test_gauss_only_coefficients_ignora_a_parte_direita() -> None:
    m = Matrix.from_rows([[0, 1], [0, 0]], aug=1)
    assert gauss(m).pivots == ((0, 1),)
    assert gauss(m, only_coefficients=True).pivots == ()


def test_steps_replay_e_pivos() -> None:
    m = Matrix.from_rows([[0, 2, 3, 8], [2, 3, 1, 5], [1, -1, -2, -5]], aug=1)
    result = rref(m)
    assert replay(m, result.steps) == result.matrix
    assert all(s.pivot is not None for s in result.steps)


# Aula 03: matrizes escalonadas e violações.
A_ESC = [[2, 3, 2, 0, 4, 5, -6], [0, 0, 1, 1, -3, 2, 0], [0, 0, 0, 0, 0, 6, 2], [0] * 7]
B_ESC = [[1, 2, 3], [0, 0, 1], [0, 0, 0]]
C_ESC = [[0, 1, 3, 0, 0, 4], [0, 0, 0, 1, 0, -3], [0, 0, 0, 0, 1, 2]]
VIOLA_1 = [[-5, 3, 0, 0], [0, 0, 0, 0], [0, 0, 1, 2]]
VIOLA_2 = [[1, 3, 2, 5], [0, 0, 7, 4], [0, 5, 1, 2]]


@pytest.mark.parametrize(
    ("rows", "echelon", "reduced"),
    [
        (A_ESC, True, False),
        (B_ESC, True, False),
        (C_ESC, True, True),
        (VIOLA_1, False, False),
        (VIOLA_2, False, False),
        ([[1, 0, 2], [0, 2, 0]], True, False),
    ],
)
def test_is_echelon_e_is_rref_aula03(rows: list[list[int]], echelon: bool, reduced: bool) -> None:
    m = Matrix.from_rows(rows)
    assert is_echelon(m) is echelon
    assert is_rref(m) is reduced


def test_rref_aula03_exemplo5_observacao() -> None:
    # A nota da aula traz -19 na posição (1, 4), mas a própria aula dá x = 19 + 6z
    # (conferido com SymPy): o correto é x - 6z = 19.
    m = Matrix.from_rows([[2, 1, -2, 10], [3, 2, 2, 1]], aug=1)
    result = rref(m)
    assert result.matrix == Matrix.from_rows([[1, 0, -6, 19], [0, 1, 10, -28]], aug=1)
    assert is_rref(result.matrix)


def test_rref_unica_aula03_exemplo3() -> None:
    # A forma escalonada da aula e a do algoritmo diferem, mas a reduzida é a mesma.
    m = Matrix.from_rows([[0, 2, 3, 8], [2, 3, 1, 5], [1, -1, -2, -5]], aug=1)
    da_aula = Matrix.from_rows([[1, -1, -2, -5], [0, 1, 1, 3], [0, 0, 1, 2]], aug=1)
    assert gauss(m).matrix != da_aula
    expected = Matrix.from_rows([[1, 0, 0, 0], [0, 1, 0, 1], [0, 0, 1, 2]], aug=1)
    assert rref(m).matrix == expected
    assert rref(da_aula).matrix == expected


def test_jordan_continua_um_escalonamento() -> None:
    m = Matrix.from_rows([[1, 1, -1], [2, -3, 1], [1, -4, 2]])
    g = gauss(m)
    j = jordan(g)
    assert j.steps[: len(g.steps)] == g.steps
    assert j.matrix == Matrix.from_rows([[1, 0, F(-2, 5)], [0, 1, F(-3, 5)], [0, 0, 0]])


@pytest.mark.parametrize(
    ("rows", "aug", "expected"),
    [
        # Aula 04, exemplo 1: p_M = 3 (p_A = 2 é testado em test_systems).
        ([[1, -1, 2, 3], [1, 2, -1, -3], [0, 2, -2, 1]], 1, 3),
        # Exemplo 2: p_M = 3; exemplo 3: p_M = 2.
        ([[0, 2, 3, 8], [2, 3, 1, 5], [1, -1, -2, -5]], 1, 3),
        ([[2, 1, -2, 10], [3, 2, 2, 1]], 1, 2),
        # Homogêneos: A tem posto 3 e 2.
        ([[1, 2, 0], [2, 1, 3], [0, 1, 1]], 0, 3),
        ([[1, 1, -1], [2, -3, 1], [1, -4, 2]], 0, 2),
        ([[0, 0], [0, 0]], 0, 0),
    ],
)
def test_rank_aula04(rows: list[list[int]], aug: int, expected: int) -> None:
    result = rank(Matrix.from_rows(rows, aug))
    assert result.rank == expected
    assert result.steps == result.echelon.steps
