"""Correção dos exercícios das aulas 10–17: aceita qualquer resposta certa, recusa as
erradas com o conceito do erro e dá nota parcial."""

from typing import Any

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from algelab import Matrix
from app.services.generator import generate
from app.services.generator_spaces import SPACE_CONCEPT_OPS
from app.services.grading import grade
from app.services.matrices import InputError


def cols(*vectors: list[int], aug: list[int] | None = None) -> dict[str, Any]:
    vs = [*vectors, *([aug] if aug else [])]
    rows = [[v[i] for v in vs] for i in range(len(vs[0]))]
    return Matrix.from_rows(rows, aug=1 if aug else 0).to_json()


def mat(rows: list[list[int]]) -> dict[str, Any]:
    return Matrix.from_rows(rows).to_json()


# ---------- combinação linear (aula 10, exemplo 3: mais de uma maneira) ----------

COMB = {"op": "combinacao", "matrix": cols([1, 2, 3], [-2, -3, -4], [4, 1, -2], aug=[5, 3, 1])}


@pytest.mark.parametrize("coeffs", [["-19", "-14", "-1"], ["-9", "-7", "0"], ["1", "0", "1"]])
def test_combinacao_aceita_qualquer_maneira(coeffs: list[str]) -> None:
    assert grade(COMB, {"is_combination": True, "coefficients": coeffs}).correto


def test_combinacao_errada() -> None:
    r = grade(COMB, {"is_combination": True, "coefficients": ["1", "1", "1"]})
    assert not r.correto and r.nota_parcial == 0.5 and r.error_concept == "combinacao-linear"
    r = grade(COMB, {"is_combination": False})
    assert not r.correto and r.nota_parcial == 0.0
    impossivel = {
        "op": "combinacao",
        "matrix": cols([1, 2, -3], [2, -1, -4], [1, 7, -5], aug=[2, 3, -5]),
    }
    assert grade(impossivel, {"is_combination": False}).correto


# ---------- LI / LD (aula 11) ----------

LD = {"op": "li", "matrix": cols([1, -2, 3], [5, 6, -1], [3, 2, 1])}


@pytest.mark.parametrize("relation", [["-1/2", "-1/2", "1"], ["1", "1", "-2"], ["-3", "-3", "6"]])
def test_li_aceita_qualquer_relacao_nao_trivial(relation: list[str]) -> None:
    assert grade(LD, {"independent": False, "relation": relation}).correto


def test_li_recusa_relacao_trivial_ou_errada() -> None:
    assert grade(LD, {"independent": False, "relation": ["0", "0", "0"]}).nota_parcial == 0.5
    assert not grade(LD, {"independent": False, "relation": ["1", "1", "1"]}).correto
    r = grade(LD, {"independent": True})
    assert not r.correto and r.error_concept == "dependencia-linear"
    li = {"op": "li", "matrix": cols([1, 0, 0], [1, 1, 0], [1, 1, 1])}
    assert grade(li, {"independent": True}).correto


# ---------- gera e base (aulas 12 e 13) ----------


def test_gera() -> None:
    e = {"op": "gera", "matrix": cols([1, 1], [1, -1])}  # Lista complementar, 9
    assert grade(e, {"spans": True}).correto
    assert grade(e, {"spans": False}).error_concept == "conjunto-gerador"


BASE = {"op": "base", "matrix": cols([1, 0, 1], [2, 0, 2], [0, 1, 1])}  # dim 2


@pytest.mark.parametrize(
    "basis",
    [[["1", "0", "1"], ["0", "1", "1"]], [["2", "0", "2"], ["1", "1", "2"]]],
)
def test_base_aceita_qualquer_base_do_subespaco(basis: list[list[str]]) -> None:
    assert grade(BASE, {"dimension": 2, "basis": basis}).correto


@pytest.mark.parametrize(
    ("basis", "motivo"),
    [
        ([["1", "0", "1"], ["2", "0", "2"]], "LD"),
        ([["1", "0", "0"], ["0", "1", "1"]], "não está no subespaço"),
        ([["1", "0", "1"]], "2 vetores"),
    ],
)
def test_base_errada_diz_o_motivo(basis: list[list[str]], motivo: str) -> None:
    r = grade(BASE, {"dimension": 2, "basis": basis})
    assert not r.correto and r.nota_parcial == 0.5 and motivo in r.feedback
    assert grade(BASE, {"dimension": 3, "basis": []}).nota_parcial == 0.0


# ---------- transformações (aulas 15–17) ----------

T15 = {"op": "nucleo-imagem", "matrix": mat([[1, 1, 0], [0, 1, 1]])}  # aula 15, exemplo 5


def test_nucleo_e_imagem_aceita_bases_equivalentes() -> None:
    assert grade(T15, {"kernel": [["-2", "2", "-2"]], "image": [["0", "1"], ["1", "0"]]}).correto
    r = grade(T15, {"kernel": [["1", "1", "1"]], "image": [["1", "0"], ["0", "1"]]})
    assert not r.correto and r.nota_parcial == 0.5 and "Núcleo" in r.feedback
    injetora = {"op": "nucleo-imagem", "matrix": mat([[1, 1], [1, -1]])}
    assert grade(injetora, {"kernel": [], "image": [["1", "1"], ["1", "-1"]]}).correto


def test_injetora_e_sobrejetora() -> None:
    t = mat([[1, 1, 0], [0, 1, 1]])
    assert grade({"op": "injetora", "matrix": t}, {"injective": False}).correto
    assert grade({"op": "sobrejetora", "matrix": t}, {"surjective": True}).correto
    assert grade({"op": "injetora", "matrix": t}, {"injective": True}).error_concept == "injetora"


def test_matriz_tl_mudanca_de_base_e_composicao() -> None:
    e = {
        "op": "matriz-tl",
        "matrix": mat([[1, 2], [-1, 0], [0, 1]]),
        "partida": [["1", "2"], ["3", "-1"]],
        "chegada": [["1", "0", "0"], ["1", "1", "0"], ["1", "1", "1"]],
    }
    assert grade(e, {"matrix": mat([[6, 4], [-3, -2], [2, -1]])}).correto
    r = grade(e, {"matrix": mat([[6, 4], [-3, -2], [2, 1]])})
    assert not r.correto and "Coluna(s) errada(s): 2" in r.feedback and r.nota_parcial == 0.5
    with pytest.raises(InputError):
        grade(e, {"matrix": mat([[6, 4]])})

    mb = {
        "op": "mudanca-base",
        "matrix": mat([[1, 0], [0, 1]]),
        "partida": [["-1", "2"], ["2", "-1"]],
        "chegada": [["1", "0"], ["1", "1"]],
    }
    assert grade(mb, {"matrix": mat([[-3, 3], [2, -1]])}).correto
    assert grade(mb, {"matrix": mat([[3, 3], [2, -1]])}).error_concept == "mudanca-de-base"

    comp = {
        "op": "composicao",
        "matrix": mat([[1, 3], [2, 5], [7, 9]]),
        "t": mat([[1, 1], [1, -1]]),
    }
    assert grade(comp, {"matrix": mat([[4, -2], [7, -3], [16, -2]])}).correto
    # [T][S] não existe aqui (2×2 · 3×2); a ordem trocada é o erro clássico em 2×2:
    comp2 = {"op": "composicao", "matrix": mat([[0, -1], [1, 0]]), "t": mat([[1, 1], [0, 1]])}
    assert grade(comp2, {"matrix": mat([[0, -1], [1, 1]])}).correto  # rotação ∘ cisalhamento
    assert not grade(comp2, {"matrix": mat([[1, -1], [1, 0]])}).correto  # [T][S]


def test_imagem_de_vetor() -> None:
    e = {"op": "imagem-vetor", "matrix": mat([[1, -3, 5], [2, 4, -1]]), "v": ["1", "1", "1"]}
    assert grade(e, {"vector": ["3", "5"]}).correto
    assert not grade(e, {"vector": ["3", "6"]}).correto


@settings(max_examples=80, deadline=None)
@given(st.sampled_from(sorted(SPACE_CONCEPT_OPS)), st.integers(1, 3), st.integers(0, 2**31 - 1))
def test_gabarito_gerado_corrige_como_certo(concept: str, dificuldade: int, seed: int) -> None:
    ex = generate(concept, dificuldade, seed)
    assert ex.enunciado["op"] == SPACE_CONCEPT_OPS[concept]
    assert grade(ex.enunciado, ex.resposta).correto
    assert "$" in ex.enunciado_md


def test_plano_dificil_compoe_duas_transformacoes() -> None:
    texts = [generate("transformacoes-do-plano", 3, s).enunciado_md for s in range(10)]
    assert all("**depois**" in t for t in texts)
