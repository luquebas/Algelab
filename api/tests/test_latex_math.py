"""Leitura de matrizes e sistemas em LaTeX (trechos copiados das listas do vault)."""

from fractions import Fraction

import pytest

from algelab import Matrix
from app.services.latex_math import NotNumeric, find_matrices, parse_cases, parse_number


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("3", Fraction(3)),
        ("-2", Fraction(-2)),
        ("+ 7", Fraction(7)),
        ("0,5", Fraction(1, 2)),
        ("1.25", Fraction(5, 4)),
        (r"\tfrac{1}{2}", Fraction(1, 2)),
        (r"-\dfrac{3}{4}", Fraction(-3, 4)),
        (r"\frac12", Fraction(1, 2)),
        ("−5", Fraction(-5)),  # sinal de menos tipográfico
    ],
)
def test_parse_number(text: str, expected: Fraction) -> None:
    assert parse_number(text) == expected


@pytest.mark.parametrize("text", ["a", "2k", r"\sqrt{2}", "", r"\tfrac{1}{0}", "a^2"])
def test_parse_number_rejeita(text: str) -> None:
    with pytest.raises(NotNumeric):
        parse_number(text)


def test_matriz_da_lista_1_q2a() -> None:
    latex = r"$A = \begin{pmatrix} 1 & -2 & 3 & -1\\ 2 & -1 & 2 & 3\\ 3 & 1 & 2 & 3 \end{pmatrix}$"
    assert find_matrices(latex) == [Matrix.from_rows([[1, -2, 3, -1], [2, -1, 2, 3], [3, 1, 2, 3]])]


def test_matriz_com_letras_e_ignorada() -> None:
    latex = (
        r"$\begin{pmatrix} 0 & a & b\\ 0 & 0 & c\\ 0 & 0 & 0 \end{pmatrix}$ e "
        r"$\begin{bmatrix} 4 & -4\\ -6 & 16 \end{bmatrix}$"
    )
    assert find_matrices(latex) == [Matrix.from_rows([[4, -4], [-6, 16]])]


def test_sistema_da_lista_1_q4b() -> None:
    latex = r"$\begin{cases} x + 2y - 3z = 0\\ 5x - 3y + z = -10\\ -2x - y + z = 1 \end{cases}$"
    s = parse_cases(latex)
    assert s is not None
    assert s.variables == ("x", "y", "z")
    assert s.matrix == Matrix.from_rows([[1, 2, -3, 0], [5, -3, 1, -10], [-2, -1, 1, 1]], aug=1)


def test_sistema_com_variavel_ausente_e_quarta_incognita() -> None:
    # Lista 1, 4(d): a incógnita t aparece por último.
    latex = (
        r"\begin{cases} x - y + 2z - t = 0\\ 3x + y + 3z + t = 0\\ "
        r"x - y - z - 5t = 0 \end{cases}"
    )
    s = parse_cases(latex)
    assert s is not None
    assert s.variables == ("x", "y", "z", "t")
    assert s.matrix.rows[2] == tuple(Fraction(v) for v in (1, -1, -1, -5, 0))


def test_sistema_com_fracao_e_espacamento() -> None:
    latex = r"$$\begin{cases} 2x + \tfrac{1}{2}y = 2\\[2mm] x - y = 0 \end{cases}$$"
    s = parse_cases(latex)
    assert s is not None
    assert s.matrix.rows[0] == (Fraction(2), Fraction(1, 2), Fraction(2))


def test_termos_repetidos_somam() -> None:
    s = parse_cases(r"\begin{cases} x + x + y = 3\\ y = 1 \end{cases}")
    assert s is not None
    assert s.matrix.rows[0] == (Fraction(2), Fraction(1), Fraction(3))


def test_indices_numericos() -> None:
    s = parse_cases(r"\begin{cases} x_1 + 2x_{2} = 3\\ x_2 = 1 \end{cases}")
    assert s is not None
    assert s.variables == ("x_1", "x_2")  # x_{2} e x_2 são a mesma incógnita


@pytest.mark.parametrize(
    "latex",
    [
        # Parâmetros (Lista 1, 5, 9, 11 e 13): não há gabarito numérico.
        r"\begin{cases} mx + 3y = 12\\ 2x + \tfrac{1}{2}y = 2 \end{cases}",
        r"\begin{cases} x + 2y + kz = 1\\ 2x + ky + 8z = 3 \end{cases}",
        r"\begin{cases} x + (k + 1)z + w = 1\\ x + z = 2 \end{cases}",
        r"\begin{cases} 4x + y + (a^2 - 14)z = a + 2\\ x = 1 \end{cases}",
        # Termo independente literal (Lista 1, 7).
        r"\begin{cases} x + 2y + 3z - 3t = a\\ 2x - 5y = b \end{cases}",
        # Incógnita no denominador (Lista 1, 10).
        r"\begin{cases} \dfrac{2}{u} + \dfrac{3}{v} = 8\\ "
        r"\dfrac{1}{u} - \dfrac{1}{v} = -1 \end{cases}",
    ],
)
def test_sistemas_nao_lineares_ou_com_parametro(latex: str) -> None:
    assert parse_cases(latex) is None


def test_sem_cases() -> None:
    assert parse_cases("x + y = 1") is None


def test_ordem_usual_mesmo_sem_x_na_primeira_equacao() -> None:
    s = parse_cases(r"\begin{cases} y + z = 1\\ x - y = 2\\ x_ = 0 \end{cases}")
    assert s is None  # "x_" não é incógnita válida
    s = parse_cases(r"\begin{cases} y + 2z = 1\\ x - y = 2 \end{cases}")
    assert s is not None
    assert s.variables == ("x", "y", "z")
    assert s.matrix == Matrix.from_rows([[0, 1, 2, 1], [1, -1, 0, 2]], aug=1)


def test_letras_fora_do_padrao_seguem_a_ordem_de_aparicao() -> None:
    s = parse_cases(r"\begin{cases} b + a = 1\\ a - b = 0 \end{cases}")
    assert s is not None
    assert s.variables == ("b", "a")
