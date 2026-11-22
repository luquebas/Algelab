"""Correção (sem banco) com exemplos das aulas e entrada malformada."""

from fractions import Fraction
from typing import Any

import pytest

from algelab import Matrix
from app.services.grading import grade, grade_self_assessment
from app.services.matrices import InputError, parse_matrix, parse_scalar, parse_vector


def enunciado(op: str, rows: list[list[Any]], aug: int = 0) -> dict[str, Any]:
    return {"op": op, "matrix": {"rows": rows, "aug": aug}}


def mat(rows: list[list[Any]], aug: int = 0) -> dict[str, Any]:
    return {"rows": rows, "aug": aug}


# Aula 03, exemplo 5
SPI = [[2, 1, -2, 10], [3, 2, 2, 1]]
# Aula 03, exemplo 3
SPD = [[0, 2, 3, 8], [2, 3, 1, 5], [1, -1, -2, -5]]
# Aula 03, exemplo 2
SI = [[1, -1, 2, 3], [1, 2, -1, -3], [0, 2, -2, 1]]


# ---------- matrizes ----------


def test_parse_scalar_and_vector() -> None:
    assert parse_scalar("3/2") == Fraction(3, 2)
    assert parse_vector([1, "1/2"], length=2) == (Fraction(1), Fraction(1, 2))
    bads: list[Any] = [1.5, True, None, "x", "1" * 30]
    for bad in bads:
        with pytest.raises(InputError):
            parse_scalar(bad)
    with pytest.raises(InputError):
        parse_vector([1, 2], length=3)
    with pytest.raises(InputError):
        parse_vector("12")


def test_parse_matrix_limits() -> None:
    assert parse_matrix(mat([[1, 2]], 1)) == Matrix.from_rows([[1, 2]], aug=1)
    invalid: list[Any] = [
        None,
        {"rows": []},
        {"rows": [[1]] * 11},
        {"rows": [[1] * 11]},
        {"rows": [[1, 2], [3]]},
        {"rows": [[1]], "aug": True},
        {"rows": [[1]], "aug": 1},
    ]
    for bad in invalid:
        with pytest.raises(InputError):
            parse_matrix(bad)


# ---------- correção ----------


def test_escalonamento_aceita_qualquer_forma_escalonada_equivalente() -> None:
    e = enunciado("escalonamento", SPI, 1)
    assert grade(e, {"matrix": mat([[2, 1, -2, 10], [0, 1, 10, -28]], 1)}).correto
    assert grade(e, {"matrix": mat([[1, 0, -6, 19], [0, 1, 10, -28]], 1)}).correto
    r = grade(e, {"matrix": mat([[2, 1, -2, 10], [0, 1, 10, 0]], 1)})
    assert not r.correto and "equivalente" in r.feedback
    r = grade(e, {"matrix": mat([[0, 1, 10, -28], [2, 1, -2, 10]], 1)})
    assert not r.correto and "forma escalonada" in r.feedback


def test_rref() -> None:
    e = enunciado("rref", SPI, 1)
    assert grade(e, {"matrix": mat([[1, 0, -6, 19], [0, 1, 10, -28]], 1)}).correto
    # O -19 que estava no vault agora é marcado como erro.
    r = grade(e, {"matrix": mat([[1, 0, -6, -19], [0, 1, 10, -28]], 1)})
    assert not r.correto and "equivalente" in r.feedback
    r = grade(e, {"matrix": mat([[2, 1, -2, 10], [0, 1, 10, -28]], 1)})
    assert not r.correto and "reduzida" in r.feedback


def test_answer_matrix_with_wrong_shape() -> None:
    with pytest.raises(InputError, match="2×4"):
        grade(enunciado("rref", SPI, 1), {"matrix": mat([[1, 0], [0, 1]])})


def test_posto() -> None:
    e = enunciado("posto", SI, 1)
    assert grade(e, {"rank": 3}).correto
    assert not grade(e, {"rank": 2}).correto
    with pytest.raises(InputError):
        grade(e, {"rank": "3"})


@pytest.mark.parametrize(("rows", "kind"), [(SPD, "SPD"), (SPI, "SPI"), (SI, "SI")])
def test_classificacao(rows: list[list[int]], kind: str) -> None:
    e = enunciado("classificacao", rows, 1)
    assert grade(e, {"kind": kind}).correto
    other = next(k for k in ["SPD", "SPI", "SI"] if k != kind)
    r = grade(e, {"kind": other})
    assert not r.correto and "p_A" in r.feedback


def test_classificacao_kind_invalido() -> None:
    with pytest.raises(InputError):
        grade(enunciado("classificacao", SPD, 1), {"kind": "talvez"})


def test_solucao_aceita_formas_equivalentes() -> None:
    e = enunciado("solucao", SPI, 1)
    # Forma da aula: (19, -28, 0) + α(6, -10, 1)
    assert grade(
        e, {"kind": "SPI", "particular": [19, -28, 0], "directions": [[6, -10, 1]]}
    ).correto
    # Outra solução particular (α = 1) e direção multiplicada por -2
    assert grade(
        e, {"kind": "SPI", "particular": [25, -38, 1], "directions": [[-12, 20, -2]]}
    ).correto


@pytest.mark.parametrize(
    ("resposta", "fragment"),
    [
        ({"kind": "SPI", "particular": [0, 0, 0], "directions": [[6, -10, 1]]}, "particular"),
        ({"kind": "SPI", "particular": [19, -28, 0], "directions": [[1, 0, 0]]}, "homogêneo"),
        ({"kind": "SPI", "particular": [19, -28, 0], "directions": []}, "1 direções"),
        (
            {"kind": "SPI", "particular": [19, -28, 0], "directions": [[6, -10, 1], [12, -20, 2]]},
            "1 direções",
        ),
    ],
)
def test_solucao_parcial(resposta: dict[str, Any], fragment: str) -> None:
    r = grade(enunciado("solucao", SPI, 1), resposta)
    assert not r.correto
    assert r.nota_parcial == 0.5
    assert fragment in r.feedback


def test_solucao_dependentes_com_duas_livres() -> None:
    # Aula 03, exemplo 4: duas variáveis livres; direções repetidas não bastam.
    e = enunciado("solucao", [[1, -1, -1, 2, 1], [2, -2, -1, 3, 3], [-1, 1, -1, 0, -3]], 1)
    ok = {"kind": "SPI", "particular": [2, 0, 1, 0], "directions": [[1, 1, 0, 0], [-1, 0, 1, 1]]}
    assert grade(e, ok).correto
    dup = {"kind": "SPI", "particular": [2, 0, 1, 0], "directions": [[1, 1, 0, 0], [2, 2, 0, 0]]}
    assert not grade(e, dup).correto


def test_solucao_spd_e_si() -> None:
    assert grade(
        enunciado("solucao", SPD, 1), {"kind": "SPD", "particular": [0, 1, 2], "directions": []}
    ).correto
    assert grade(enunciado("solucao", SI, 1), {"kind": "SI"}).correto
    r = grade(enunciado("solucao", SI, 1), {"kind": "SPD", "particular": [0, 0, 0]})
    assert not r.correto and r.nota_parcial == 0.0


def test_solucao_entrada_malformada() -> None:
    e = enunciado("solucao", SPI, 1)
    with pytest.raises(InputError):
        grade(e, {"kind": "SPI", "particular": [1, 2]})
    with pytest.raises(InputError):
        grade(e, {"kind": "SPI", "particular": [19, -28, 0], "directions": "x"})


def test_inversa_aula06() -> None:
    e = enunciado("inversa", [[1, 0, 2], [2, -1, 3], [4, 1, 8]])
    right = mat([[-11, 2, 2], [-4, 0, 1], [6, -1, -1]])
    assert grade(e, {"invertible": True, "inverse": right}).correto
    r = grade(e, {"invertible": True, "inverse": mat([[1, 0, 0], [0, 1, 0], [0, 0, 1]])})
    assert not r.correto and "A·B = I" in r.feedback
    assert not grade(e, {"invertible": False}).correto

    singular = enunciado("inversa", [[1, 0, 1], [1, 2, 1], [0, 2, 0]])
    assert grade(singular, {"invertible": False}).correto
    assert not grade(singular, {"invertible": True, "inverse": right}).correto
    with pytest.raises(InputError):
        grade(singular, {"invertible": "sim"})


@pytest.mark.parametrize(
    "bad",
    [
        {"op": "determinante", "matrix": mat([[1]])},
        {"op": "rref", "matrix": None},
        {"matrix": mat([[1]])},
        enunciado("classificacao", [[1, 2], [3, 4]]),
    ],
)
def test_enunciado_invalido_e_erro_de_dados(bad: dict[str, Any]) -> None:
    with pytest.raises(ValueError) as info:
        grade(bad, {"kind": "SPD"})
    assert not isinstance(info.value, InputError)


def test_self_assessment() -> None:
    assert grade_self_assessment({"self_assessment": True}).correto
    r = grade_self_assessment({"self_assessment": False})
    assert not r.correto and r.nota_parcial == 0.0
    with pytest.raises(InputError):
        grade_self_assessment({"self_assessment": "sim"})


# ---------- questão de várias partes (Lista 1, 2: RREF, posto e nulidade) ----------

# Lista 1 (2019.1), 2(c): RREF [[1,0,2],[0,1,1],[0,0,0],[0,0,0]], posto 2, nulidade 1.
L1_Q2C = [[0, 2, 2], [1, 1, 3], [3, -4, 2], [2, -3, 1]]
L1_Q2C_RREF = [[1, 0, 2], [0, 1, 1], [0, 0, 0], [0, 0, 0]]


def _partes(parts: list[str]) -> dict[str, Any]:
    return {**enunciado("rref", L1_Q2C), "partes": parts}


def test_rref_posto_nulidade_tudo_certo() -> None:
    r = grade(
        _partes(["rref", "posto", "nulidade"]),
        {"matrix": mat(L1_Q2C_RREF), "rank": 2, "nullity": 1},
    )
    assert r.correto and r.nota_parcial == 1.0


def test_rref_posto_nulidade_nota_parcial() -> None:
    # RREF e posto certos, nulidade errada: 2 de 3 partes.
    r = grade(
        _partes(["rref", "posto", "nulidade"]),
        {"matrix": mat(L1_Q2C_RREF), "rank": 2, "nullity": 2},
    )
    assert not r.correto
    assert r.nota_parcial == pytest.approx(2 / 3)
    assert "Nulidade" in r.feedback and "Posto" not in r.feedback


def test_rref_partes_aceita_fracoes_e_decimais_equivalentes() -> None:
    # Mesma RREF escrita com frações equivalentes ("4/2" = 2, "0.0" = 0).
    rows = [["1", "0", "4/2"], ["0", "1", "1"], ["0", "0", "0.0"], ["0", "0", "0"]]
    r = grade(_partes(["rref", "posto"]), {"matrix": mat(rows), "rank": 2})
    assert r.correto


def test_rref_partes_so_as_pedidas() -> None:
    # Sem "nulidade" nas partes, o campo não é exigido.
    r = grade(_partes(["rref", "posto"]), {"matrix": mat(L1_Q2C_RREF), "rank": 2})
    assert r.correto


def test_rref_partes_campo_faltando_e_erro_de_entrada() -> None:
    with pytest.raises(InputError, match="rank"):
        grade(_partes(["rref", "posto"]), {"matrix": mat(L1_Q2C_RREF)})


@pytest.mark.parametrize("parts", [[], ["determinante"], "rref"])
def test_rref_partes_invalidas_e_erro_de_dados(parts: Any) -> None:
    with pytest.raises(ValueError, match="partes"):
        grade(_partes(parts), {"matrix": mat(L1_Q2C_RREF)})


# ---------- passo a passo e conceito do erro ----------

A2 = [[1, 2], [3, 4]]


def _passo(op: str, rows: list[int], factor: str | None, matriz: list[list[Any]]) -> dict[str, Any]:
    return {"op": op, "rows": rows, "factor": factor, "matrix": mat(matriz)}


def test_passos_certos_chegam_na_resposta() -> None:
    passos = [_passo("add", [1, 0], "-3", [[1, 2], [0, -2]])]
    r = grade(enunciado("escalonamento", A2), {"passos": passos})
    assert r.correto and r.error_step is None


def test_passos_ate_a_rref() -> None:
    passos = [
        _passo("add", [1, 0], "-3", [[1, 2], [0, -2]]),
        _passo("scale", [1], "-1/2", [[1, 2], [0, 1]]),
        _passo("add", [0, 1], "-2", [[1, 0], [0, 1]]),
    ]
    assert grade(enunciado("rref", A2), {"passos": passos}).correto


def test_erro_de_conta_no_passo_e_gravado() -> None:
    # L2 → L2 - 3L1 dá (0, -2); o aluno escreveu (0, -1): erro ao zerar abaixo do pivô.
    passos = [_passo("add", [1, 0], "-3", [[1, 2], [0, -1]])]
    r = grade(enunciado("escalonamento", A2), {"passos": passos})
    assert not r.correto
    assert (r.error_step, r.error_concept) == (1, "operacoes-elementares")
    assert "Passo 1" in r.feedback and "linha 2" in r.feedback and "L2" in r.feedback


def test_erro_no_segundo_passo_da_nota_pelos_anteriores() -> None:
    passos = [
        _passo("add", [1, 0], "-3", [[1, 2], [0, -2]]),
        _passo("scale", [1], "-1/2", [[1, 2], [0, 2]]),  # devia ser (0, 1)
    ]
    r = grade(enunciado("rref", A2), {"passos": passos})
    assert r.error_step == 2
    assert r.nota_parcial == pytest.approx(0.25)  # metade do peso, 1 de 2 passos certos


def test_operacao_invalida_e_erro_do_aluno() -> None:
    passos = [_passo("scale", [0], "0", [[0, 0], [3, 4]])]
    r = grade(enunciado("escalonamento", A2), {"passos": passos})
    assert not r.correto and r.error_step == 1
    assert "inválida" in r.feedback


def test_passos_certos_mas_parou_antes() -> None:
    # Contas certas, mas a matriz final não está escalonada: erro de escalonamento.
    passos = [_passo("swap", [0, 1], None, [[3, 4], [1, 2]])]
    r = grade(enunciado("escalonamento", A2), {"passos": passos})
    assert not r.correto
    assert (r.error_step, r.error_concept) == (None, "escalonamento")


@pytest.mark.parametrize(
    "passos",
    [[], "x", [{"op": "girar", "rows": [0], "matrix": mat(A2)}], [{"op": "swap", "rows": "01"}]],
)
def test_passos_malformados(passos: Any) -> None:
    with pytest.raises(InputError):
        grade(enunciado("escalonamento", A2), {"passos": passos})


def test_passo_com_matriz_de_outro_tamanho() -> None:
    with pytest.raises(InputError, match="2×2"):
        grade(
            enunciado("escalonamento", A2),
            {"passos": [_passo("add", [1, 0], "-3", [[1, 2, 0], [0, -2, 0]])]},
        )


@pytest.mark.parametrize(
    ("op", "rows", "resposta", "concept"),
    [
        ("escalonamento", A2, {"matrix": mat(A2)}, "escalonamento"),
        # [[1, 2], [2, 4]] tem posto 1; [[1, 2], [0, 1]] está escalonada mas tem posto 2.
        (
            "escalonamento",
            [[1, 2], [2, 4]],
            {"matrix": mat([[1, 2], [0, 1]])},
            "operacoes-elementares",
        ),
        ("rref", A2, {"matrix": mat([[1, 2], [0, 1]])}, "rref"),
        ("posto", A2, {"rank": 1}, "posto"),
        ("classificacao", SPD, {"kind": "SI"}, "teorema-do-posto"),
        ("solucao", SPD, {"kind": "SPD", "particular": ["0", "0", "0"]}, "solucao-parametrica"),
        ("inversa", A2, {"invertible": False}, "matriz-inversa"),
    ],
)
def test_conceito_do_erro(
    op: str, rows: list[list[int]], resposta: dict[str, Any], concept: str
) -> None:
    aug = 1 if op in ("classificacao", "solucao") else 0
    r = grade(enunciado(op, rows, aug), resposta)
    assert not r.correto and r.error_concept == concept


def test_resposta_certa_nao_tem_conceito_de_erro() -> None:
    r = grade(enunciado("posto", A2), {"rank": 2})
    assert r.correto and r.error_concept is None and r.error_step is None
