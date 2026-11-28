"""Resolução dos exercícios: o gabarito em LaTeX e o link do laboratório.

O teste principal roda o laboratório com a entrada do link de cada exercício gerado e
confere que ele chega ao mesmo gabarito da correção.
"""

from typing import Any

import pytest

from app.schemas import LabIn
from app.services.answers import answer_key
from app.services.generator import GENERATED_OPS, generate
from app.services.lab import ALGORITHMS, run_lab
from app.services.solutions import (
    lab_link,
    solution_markdown,
    solve_exercise,
    tex_matrix,
    tex_vector,
)

CONCEPTS = sorted(GENERATED_OPS)


def _check_lab_matches_key(
    enunciado: dict[str, Any], key: dict[str, Any], out: dict[str, Any]
) -> None:
    """O resultado do laboratório bate com o gabarito (`answers.answer_key`)."""
    op = enunciado["op"]
    if op in ("rref", "escalonamento"):
        assert out["matrix"] == key["matrix"]
    elif op == "posto":
        assert out["rank"] == key["rank"]
    elif op in ("classificacao", "solucao"):
        # A classificação sai dos pivôs da RREF da aumentada.
        n = len(out["matrix"]["rows"][0]) - 1  # incógnitas
        pivot_cols = [j for _, j in out["pivots"]]
        kind = "SI" if n in pivot_cols else "SPD" if len(pivot_cols) == n else "SPI"
        assert kind == key["kind"]
    elif op == "inversa":
        assert (out["invertible"], out["inverse"]) == (key["invertible"], key["inverse"])
    elif op == "combinacao":
        assert out["is_combination"] == key["is_combination"]
        assert out["coefficients"] == key["coefficients"]
    elif op == "li":
        assert (out["independent"], out["relation"]) == (key["independent"], key["relation"])
    elif op == "gera":
        # O laboratório usa o teste LI: geram ℝⁿ quando o posto é n.
        assert (out["rank"] == len(enunciado["matrix"]["rows"])) == key["spans"]
    elif op == "base":
        assert out["dimension"] == key["dimension"]
    elif op in ("nucleo-imagem", "injetora", "sobrejetora"):
        assert (out["injective"], out["surjective"]) == (key["injective"], key["surjective"])
        assert len(out["kernel"]) == len(key["kernel"])
        assert len(out["image"]) == len(key["image"])
    elif op in ("matriz-tl", "mudanca-base", "composicao"):
        assert out["result"] == key["matrix"]
    else:
        pytest.fail(f"op sem conferência: {op}")


@pytest.mark.parametrize("concept", CONCEPTS)
@pytest.mark.parametrize("dificuldade", [1, 2, 3])
@pytest.mark.parametrize("seed", [0, 7, 123])
def test_laboratorio_resolve_como_o_gabarito(concept: str, dificuldade: int, seed: int) -> None:
    g = generate(concept, dificuldade, seed)
    op = g.enunciado["op"]
    s = solve_exercise(g.enunciado)
    assert s.resolucao_md.strip()
    if op in ("imagem-vetor", "matriz-canonica"):
        assert s.lab is None
        return
    assert s.lab is not None and s.lab.algoritmo in ALGORITHMS
    out = run_lab(s.lab.algoritmo, LabIn(**s.lab.input))
    _check_lab_matches_key(g.enunciado, g.resposta, out)


def test_gabarito_recalculado_e_o_da_correcao() -> None:
    g = generate("matriz-inversa", 1, 3)
    assert g.resposta == answer_key(g.enunciado)
    s = solve_exercise(g.enunciado)
    assert s.resolucao_md == solution_markdown(g.enunciado, g.resposta)


def test_link_da_combinacao_separa_as_colunas() -> None:
    enunciado = {
        "op": "combinacao",
        "matrix": {"rows": [["1", "0", "2"], ["0", "1", "3"]], "aug": 1},
    }
    link = lab_link(enunciado)
    assert link is not None
    assert link.input == {"vectors": [["1", "0"], ["0", "1"]], "w": ["2", "3"]}


def test_link_da_mudanca_de_base_omite_a_identidade() -> None:
    enunciado = {
        "op": "mudanca-base",
        "matrix": {"rows": [["1", "0"], ["0", "1"]], "aug": 0},
        "partida": [["1", "2"], ["3", "-1"]],
    }
    link = lab_link(enunciado)
    assert link is not None
    assert link.input == {"partida": [["1", "2"], ["3", "-1"]]}


def test_tex_matrix_aumentada_e_fracoes() -> None:
    m = {"rows": [["1", "-3/2", "4"], ["0", "1", "5"]], "aug": 1}
    assert tex_matrix(m) == (
        "\\left[\\begin{array}{cc|c} 1 & -\\frac{3}{2} & 4 \\\\ 0 & 1 & 5 \\end{array}\\right]"
    )
    assert tex_matrix({"rows": [["2"]], "aug": 0}) == "\\begin{bmatrix} 2 \\end{bmatrix}"
    assert tex_vector(["1", "-1/3"]) == "(1, -\\frac{1}{3})"


def test_solucao_parametrica_mostra_os_parametros() -> None:
    enunciado = {"op": "solucao", "matrix": {"rows": [], "aug": 1}, "variables": ["x", "y"]}
    key = {"kind": "SPI", "particular": ["1", "0"], "directions": [["-2", "1"]]}
    md = solution_markdown(enunciado, key)
    assert "**SPI**" in md
    assert "(x, y) = (1, 0) + t_{1}\\,(-2, 1)" in md
