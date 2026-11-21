import pytest

from algelab import Matrix, inverse, replay


def test_inversa_aula06_exemplo6() -> None:
    a = Matrix.from_rows([[2, -5], [-1, 3]])
    result = inverse(a)
    assert result.invertible
    assert result.inverse == Matrix.from_rows([[3, 5], [1, 2]])


def test_inversa_aula06_exemplo7() -> None:
    a = Matrix.from_rows([[1, 2, 3], [1, 3, 3], [1, 2, 4]])
    assert inverse(a).inverse == Matrix.from_rows([[6, -2, -3], [-1, 1, 0], [-1, 0, 1]])


def test_inversa_aula06_exemplo11() -> None:
    a = Matrix.from_rows([[1, 0, 2], [2, -1, 3], [4, 1, 8]])
    result = inverse(a)
    assert result.inverse == Matrix.from_rows([[-11, 2, 2], [-4, 0, 1], [6, -1, -1]])
    assert result.augmented.coefficients() == Matrix.identity(3)
    assert replay(a.augment(Matrix.identity(3)), result.steps) == result.augmented


def test_sem_inversa_aula06_exemplo10() -> None:
    # Mesmas operações da aula: L2 → L2 - L1 e L3 → L3 - L2; surge linha nula à esquerda.
    a = Matrix.from_rows([[1, 0, 1], [1, 2, 1], [0, 2, 0]])
    result = inverse(a)
    assert not result.invertible
    assert result.inverse is None
    assert [s.note.split(":")[0] for s in result.steps] == ["L2 → L2 - L1", "L3 → L3 - L2"]
    assert result.augmented == Matrix.from_rows(
        [[1, 0, 1, 1, 0, 0], [0, 2, 0, -1, 1, 0], [0, 0, 0, 1, -1, 1]], aug=3
    )


def test_sem_inversa_aula06_exemplo9() -> None:
    assert inverse(Matrix.from_rows([[1, 1], [1, 1]])).inverse is None


def test_inversa_exige_matriz_quadrada_comum() -> None:
    with pytest.raises(ValueError):
        inverse(Matrix.from_rows([[1, 2, 3], [4, 5, 6]]))
    with pytest.raises(ValueError):
        inverse(Matrix.from_rows([[1, 2], [3, 4]], aug=1))
