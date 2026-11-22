"""Leitura das listas do vault: questões, itens, ids estáveis, tipo, gabarito e conceito."""

import pytest

from algelab import Matrix, rref
from app.services.vault_lists import (
    ExerciseSpec,
    VaultListError,
    build_exercises,
    classify_item,
    list_slug,
    parse_list,
)

FM = """---
tipo: lista
titulo: "Lista 1 — Sistemas Lineares"
conceitos: ["[[03 - Sistemas 3]]", "[[04 - Sistemas 4]]"]
publicar: false
---

# Lista 1
"""

LISTA = (
    FM
    + r"""
**1)** Descreva todas as possíveis matrizes $2 \times 2$ na forma escada reduzida.

**2)** Reduza as matrizes abaixo à forma escada reduzida por linha e calcule posto e nulidade:

a) $A = \begin{pmatrix} 1 & 2\\ 2 & 4 \end{pmatrix}$

b) $B = \begin{pmatrix} 1 & 0\\ 0 & 1 \end{pmatrix}$

**4)** Resolva os sistemas por escalonamento.

(a) $\begin{cases} x + 5y = 13\\ 4x + 3y = 1 \end{cases}$

(b) $\begin{cases} x + y = 1\\ x + y = 2 \end{cases}$

**5.** Determine $m$ de modo que o sistema seja indeterminado:
$$\begin{cases} mx + 3y = 12\\ 2x + y = 2 \end{cases}$$

**6)** Prove que o sistema tem solução.
- (a) caso geral; %% conceito: posto %%
- (b) caso homogêneo.
"""
)

CONCEPTS = {"03 - Sistemas 3": ["matrizes", "gauss", "rref"], "04 - Sistemas 4": ["posto"]}
KNOWN = {"matrizes", "gauss", "rref", "posto", "solucao-parametrica", "teorema-do-posto"}


@pytest.mark.parametrize(
    ("filename", "slug"),
    [
        ("Lista 1 (2019.1) - Sistemas Lineares.md", "lista1-2019"),
        ("Lista 3 (2019.1) - Dependência Linear, Bases e Soma Direta.md", "lista3-2019"),
        ("Lista Complementar 1 (2026 Q3).md", "lista-complementar1-2026"),
    ],
)
def test_list_slug(filename: str, slug: str) -> None:
    assert list_slug(filename) == slug


def test_list_slug_fora_do_padrao() -> None:
    with pytest.raises(VaultListError):
        list_slug("exercicios soltos.md")


def test_questoes_e_itens() -> None:
    vl = parse_list(LISTA, "Lista 1 (2019.1) - Sistemas Lineares.md")
    assert vl.lessons == ("03 - Sistemas 3", "04 - Sistemas 4")
    assert [i.label for i in vl.items] == ["1", "2(a)", "2(b)", "4(a)", "4(b)", "5", "6(a)", "6(b)"]
    q2a = vl.items[1]
    assert q2a.stem.startswith("Reduza as matrizes")
    assert q2a.text.startswith("a) $A =")
    # O enunciado do item inclui o comum da questão, para ser lido sozinho.
    assert "Reduza as matrizes" in q2a.body and "pmatrix" in q2a.body


def test_sem_frontmatter_ou_tipo_errado() -> None:
    with pytest.raises(VaultListError):
        parse_list("**1)** x", "Lista 1 (2019.1).md")
    with pytest.raises(VaultListError):
        parse_list("---\ntipo: aula\n---\n**1)** x", "Lista 1 (2019.1).md")


def test_questao_repetida() -> None:
    with pytest.raises(VaultListError, match="repetida"):
        parse_list(FM + "**1)** a\n\n**1)** b\n", "Lista 1 (2019.1).md")


def _exercises() -> dict[str, ExerciseSpec]:
    vl = parse_list(LISTA, "Lista 1 (2019.1) - Sistemas Lineares.md")
    return {e.id: e for e in build_exercises(vl, CONCEPTS, KNOWN)}


def test_ids_estaveis_e_fonte() -> None:
    exs = _exercises()
    assert list(exs) == [
        "lista1-2019-q1",
        "lista1-2019-q2a",
        "lista1-2019-q2b",
        "lista1-2019-q4a",
        "lista1-2019-q4b",
        "lista1-2019-q5",
        "lista1-2019-q6a",
        "lista1-2019-q6b",
    ]
    e = exs["lista1-2019-q4b"]
    assert e.fonte == {"arquivo": "Lista 1 (2019.1) - Sistemas Lineares.md", "questao": "4(b)"}


def test_rref_com_posto_e_nulidade() -> None:
    e = _exercises()["lista1-2019-q2a"]
    assert e.tipo == "computavel" and e.concept_slug == "rref"
    assert e.enunciado is not None
    assert e.enunciado["partes"] == ["rref", "posto", "nulidade"]
    m = Matrix.from_rows([[1, 2], [2, 4]])
    assert e.resposta == {"matrix": rref(m).matrix.to_json(), "rank": 1, "nullity": 1}
    assert e.secondary == (("posto", 0.5),)


def test_sistema_spd_e_si() -> None:
    exs = _exercises()
    a = exs["lista1-2019-q4a"]
    assert a.concept_slug == "solucao-parametrica"
    assert a.enunciado is not None
    assert a.enunciado["variables"] == ["x", "y"]
    assert a.resposta == {"kind": "SPD", "particular": ["-2", "3"], "directions": []}
    assert exs["lista1-2019-q4b"].resposta == {"kind": "SI"}


def test_parametro_vira_aberta_com_conceito_padrao() -> None:
    e = _exercises()["lista1-2019-q5"]
    assert e.tipo == "aberta" and e.enunciado is None and e.resposta is None
    # Primeiro conceito da primeira aula citada em `conceitos`.
    assert e.concept_slug == "matrizes"


def test_marcacao_de_conceito_e_comentario_removido() -> None:
    exs = _exercises()
    a, b = exs["lista1-2019-q6a"], exs["lista1-2019-q6b"]
    assert a.concept_slug == "posto"
    assert "%%" not in a.enunciado_md
    assert b.concept_slug == "matrizes"  # a marcação vale só para o item em que está


def test_conceito_inexistente_falha() -> None:
    texto = FM + "**1)** Prove algo. %% conceito: nao-existe %%\n"
    vl = parse_list(texto, "Lista 1 (2019.1).md")
    with pytest.raises(VaultListError, match="nao-existe"):
        build_exercises(vl, CONCEPTS, KNOWN)


def test_demonstracao_nunca_e_computavel() -> None:
    vl = parse_list(
        FM
        + r"**1)** Mostre que $\begin{pmatrix} 1 & 0\\ 0 & 1 \end{pmatrix}$ está na "
        + "forma escada reduzida.",
        "Lista 1 (2019.1).md",
    )
    assert classify_item(vl.items[0]) is None
