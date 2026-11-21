from fractions import Fraction

import pytest

from algelab import Matrix, SystemKind, classify, solve

F = Fraction


def v(*xs: int | Fraction) -> tuple[Fraction, ...]:
    return tuple(Fraction(x) for x in xs)


def system(rows: list[list[int]]) -> Matrix:
    return Matrix.from_rows(rows, aug=1)


@pytest.mark.parametrize(
    ("rows", "kind", "rank_a", "rank_m", "n_free"),
    [
        # Aula 02, exemplos 1, 2 e 3.
        ([[1, 2, 1, 1, 1], [1, 3, -1, 2, 2]], SystemKind.SPI, 2, 2, 2),
        ([[2, 1, -2, 10], [3, 2, 2, 1]], SystemKind.SPI, 2, 2, 1),
        ([[1, 2, -3, -1], [3, -1, 2, 7], [5, 3, -4, 2]], SystemKind.SI, 2, 3, None),
        # Aula 04, exemplos 1 e 2.
        ([[1, -1, 2, 3], [1, 2, -1, -3], [0, 2, -2, 1]], SystemKind.SI, 2, 3, None),
        ([[0, 2, 3, 8], [2, 3, 1, 5], [1, -1, -2, -5]], SystemKind.SPD, 3, 3, 0),
        # Aula 04, homogêneos.
        ([[1, 2, 0, 0], [2, 1, 3, 0], [0, 1, 1, 0]], SystemKind.SPD, 3, 3, 0),
        ([[1, 1, -1, 0], [2, -3, 1, 0], [1, -4, 2, 0]], SystemKind.SPI, 2, 2, 1),
    ],
)
def test_classify_teorema_do_posto(
    rows: list[list[int]], kind: SystemKind, rank_a: int, rank_m: int, n_free: int | None
) -> None:
    c = classify(system(rows))
    assert (c.kind, c.rank_a, c.rank_m, c.n_free) == (kind, rank_a, rank_m, n_free)
    assert c.n_vars == len(rows[0]) - 1
    assert c.steps == c.echelon.steps


def test_classify_exige_matriz_aumentada() -> None:
    with pytest.raises(ValueError):
        classify(Matrix.from_rows([[1, 2], [3, 4]]))
    with pytest.raises(ValueError):
        solve(Matrix.from_rows([[1, 2, 3]], aug=2))


def test_descricoes() -> None:
    assert SystemKind.SPD.description == "sistema possível e determinado (solução única)"
    assert "infinitas" in SystemKind.SPI.description
    assert "sem solução" in SystemKind.SI.description


def test_solve_aula02_exemplo1() -> None:
    # x1 = -1 - 5x3 + x4, x2 = 1 + 2x3 - x4
    s = solve(system([[1, 2, 1, 1, 1], [1, 3, -1, 2, 2]])).solution
    assert s is not None
    assert s.pivot_vars == (0, 1)
    assert s.free_vars == (2, 3)
    assert s.particular == v(-1, 1, 0, 0)
    assert s.directions == (v(-5, 2, 1, 0), v(1, -1, 0, 1))


def test_solve_aula03_exemplo5() -> None:
    # (x, y, z) = (19, -28, 0) + α(6, -10, 1); α = 1, 0, -1 dão as soluções da aula.
    s = solve(system([[2, 1, -2, 10], [3, 2, 2, 1]])).solution
    assert s is not None
    assert s.particular == v(19, -28, 0)
    assert s.directions == (v(6, -10, 1),)
    assert s.evaluate([1]) == v(25, -38, 1)
    assert s.evaluate([0]) == v(19, -28, 0)
    assert s.evaluate(["-1"]) == v(13, -18, -1)


def test_solve_aula03_exemplo4() -> None:
    # (2, 0, 1, 0) + α(1, 1, 0, 0) + β(-1, 0, 1, 1)
    s = solve(system([[1, -1, -1, 2, 1], [2, -2, -1, 3, 3], [-1, 1, -1, 0, -3]])).solution
    assert s is not None
    assert s.free_vars == (1, 3)
    assert s.particular == v(2, 0, 1, 0)
    assert s.directions == (v(1, 1, 0, 0), v(-1, 0, 1, 1))


def test_solve_aula03_exemplo3_spd() -> None:
    result = solve(system([[0, 2, 3, 8], [2, 3, 1, 5], [1, -1, -2, -5]]))
    assert result.classification.kind is SystemKind.SPD
    assert result.solution is not None
    assert result.solution.particular == v(0, 1, 2)
    assert result.solution.directions == ()
    assert result.steps == result.reduced.steps


def test_solve_aula04_homogeneo_infinitas() -> None:
    # (x, y, z) = α(2/5, 3/5, 1)
    s = solve(system([[1, 1, -1, 0], [2, -3, 1, 0], [1, -4, 2, 0]])).solution
    assert s is not None
    assert s.particular == v(0, 0, 0)
    assert s.directions == (v(F(2, 5), F(3, 5), 1),)


def test_solve_si_sem_solucao() -> None:
    result = solve(system([[1, -1, 2, 3], [1, 2, -1, -3], [0, 2, -2, 1]]))
    assert result.classification.kind is SystemKind.SI
    assert result.solution is None


def test_evaluate_numero_errado_de_parametros() -> None:
    s = solve(system([[2, 1, -2, 10], [3, 2, 2, 1]])).solution
    assert s is not None
    with pytest.raises(ValueError):
        s.evaluate([1, 2])
