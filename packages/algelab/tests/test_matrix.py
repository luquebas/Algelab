from fractions import Fraction

import pytest

from algelab import Matrix, format_fraction, to_fraction


def test_to_fraction_accepts_int_fraction_and_text() -> None:
    assert to_fraction(3) == Fraction(3)
    assert to_fraction(Fraction(1, 2)) == Fraction(1, 2)
    assert to_fraction("3/2") == Fraction(3, 2)
    assert to_fraction(" -4 ") == Fraction(-4)


@pytest.mark.parametrize("bad", [1.5, True, None])
def test_to_fraction_rejects_float_bool_and_others(bad: object) -> None:
    with pytest.raises(TypeError):
        to_fraction(bad)  # type: ignore[arg-type]


@pytest.mark.parametrize("bad", ["abc", "1/0", ""])
def test_to_fraction_rejects_invalid_text(bad: str) -> None:
    with pytest.raises(ValueError):
        to_fraction(bad)


def test_format_fraction() -> None:
    assert format_fraction(Fraction(3, 2)) == "3/2"
    assert format_fraction(Fraction(-6, 2)) == "-3"
    assert format_fraction(Fraction(0)) == "0"


def test_from_rows_shape_and_access() -> None:
    m = Matrix.from_rows([[1, "3/2", 0], [2, 4, 5]], aug=1)
    assert (m.nrows, m.ncols, m.ncoef, m.aug) == (2, 3, 2, 1)
    assert m[0, 1] == Fraction(3, 2)


@pytest.mark.parametrize(
    ("rows", "aug"),
    [([], 0), ([[]], 0), ([[1, 2], [3]], 0), ([[1, 2]], 2), ([[1, 2]], -1)],
)
def test_invalid_matrices(rows: list[list[int]], aug: int) -> None:
    with pytest.raises(ValueError):
        Matrix.from_rows(rows, aug)


def test_direct_constructor_requires_fractions() -> None:
    with pytest.raises(TypeError):
        Matrix(((1, 2),))  # type: ignore[arg-type]


def test_identity() -> None:
    assert Matrix.identity(2) == Matrix.from_rows([[1, 0], [0, 1]])
    with pytest.raises(ValueError):
        Matrix.identity(0)


def test_json_round_trip() -> None:
    m = Matrix.from_rows([[1, "-3/2"], [0, 7]], aug=1)
    data = m.to_json()
    assert data == {"rows": [["1", "-3/2"], ["0", "7"]], "aug": 1}
    assert Matrix.from_json(data) == m


@pytest.mark.parametrize("data", [{"rows": "x"}, {"rows": [1, 2]}, {"rows": [["1"]], "aug": "0"}])
def test_from_json_rejects_bad_payload(data: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        Matrix.from_json(data)


def test_with_rows_keeps_aug() -> None:
    m = Matrix.from_rows([[1, 2]], aug=1)
    assert m.with_rows([[Fraction(5), Fraction(6)]]) == Matrix.from_rows([[5, 6]], aug=1)


def test_leading_col() -> None:
    m = Matrix.from_rows([[0, 0, 3], [0, 0, 0]])
    assert m.leading_col(0) == 2
    assert m.leading_col(1) is None


def test_coefficients_augmented_part_and_augment() -> None:
    a = Matrix.from_rows([[1, 2], [3, 4]])
    b = Matrix.from_rows([[5], [6]])
    m = a.augment(b)
    assert m == Matrix.from_rows([[1, 2, 5], [3, 4, 6]], aug=1)
    assert m.coefficients() == a
    assert m.augmented_part() == b
    with pytest.raises(ValueError):
        a.augmented_part()
    with pytest.raises(ValueError):
        m.augment(b)
    with pytest.raises(ValueError):
        a.augment(Matrix.from_rows([[1]]))


def test_transpose() -> None:
    a = Matrix.from_rows([[1, 2, 3], [4, 5, 6]])
    assert a.transpose() == Matrix.from_rows([[1, 4], [2, 5], [3, 6]])
    with pytest.raises(ValueError):
        Matrix.from_rows([[1, 2]], aug=1).transpose()


def test_matmul_aula06_exemplos_1_e_6() -> None:
    # Aula 06, exemplo 1: [8 -4 5]·[3 2 -2]ᵗ = 6
    assert Matrix.from_rows([[8, -4, 5]]) @ Matrix.from_rows([[3], [2], [-2]]) == (
        Matrix.from_rows([[6]])
    )
    # Exemplo 6: A·B = B·A = I
    a = Matrix.from_rows([[2, -5], [-1, 3]])
    b = Matrix.from_rows([[3, 5], [1, 2]])
    assert a @ b == Matrix.identity(2)
    assert b @ a == Matrix.identity(2)


def test_matmul_rejects_incompatible_and_augmented() -> None:
    with pytest.raises(ValueError):
        Matrix.from_rows([[1, 2]]) @ Matrix.from_rows([[1, 2]])
    with pytest.raises(ValueError):
        Matrix.from_rows([[1, 2]], aug=1) @ Matrix.from_rows([[1], [2]])
