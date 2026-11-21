"""O grafo de content/concepts.yaml passa nas regras do seed e nos cenários A–D.

Usa a implementação de referência (docs/recomendacao_ref.py) como oráculo.
"""

import importlib.util
import sys
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
CONCEPTS = ROOT / "content" / "concepts.yaml"
REF = ROOT / "docs" / "recomendacao_ref.py"


def _load_ref() -> ModuleType:
    spec = importlib.util.spec_from_file_location("recomendacao_ref", REF)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # @dataclass procura o módulo em sys.modules
    spec.loader.exec_module(module)
    return module


ref = _load_ref()
concepts, prereqs, order = ref.load_graph(str(CONCEPTS))

OK = [True] * 8
T, F = True, False
BASE = {
    s: OK
    for s in [
        "equacao-linear",
        "sistemas-lineares",
        "operacoes-elementares",
        "escalonamento",
        "matrizes",
        "gauss",
        "rref",
        "solucao-parametrica",
        "posto",
        "teorema-do-posto",
        "sistemas-homogeneos",
        "espacos-vetoriais",
        "subespacos",
        "combinacao-linear",
        "conjunto-gerado",
        "conjunto-gerador",
    ]
}

HIST_A = {
    **BASE,
    "dependencia-linear": [T, F, T, F, F, T, F, F, T, F],  # ≈ 40%
    "base-e-dimensao": [F, F],
}
HIST_B = {
    **BASE,
    "posto": [T, F, F, T, F],
    "teorema-do-posto": [F, T, F, F],
    "sistemas-homogeneos": [F, F, T],
    "dependencia-linear": [F, T, F, F],
    "base-e-dimensao": [T, F, F],
    "transformacoes-lineares": OK,
}
HIST_C = {**BASE, "dependencia-linear": OK, "base-e-dimensao": [T, F, T, F]}


def test_graph_is_valid() -> None:
    assert len(concepts) == len(order)
    for slug, ps in prereqs.items():
        for p in ps:
            assert concepts[p]["ordem"] < concepts[slug]["ordem"]


def test_ordem_is_unique_and_sequential() -> None:
    ordens = sorted(c["ordem"] for c in concepts.values())
    assert ordens == list(range(1, len(concepts) + 1))


def test_algoritmo_is_unique() -> None:
    algoritmos = [c["algoritmo"] for c in concepts.values() if "algoritmo" in c]
    assert len(algoritmos) == len(set(algoritmos))


@pytest.mark.parametrize(
    ("target", "correct", "history", "expected"),
    [
        pytest.param("base-e-dimensao", F, HIST_A, ("voltar", "dependencia-linear"), id="A"),
        pytest.param("nucleo-e-imagem", F, HIST_B, ("voltar", "posto"), id="B"),
        pytest.param("base-e-dimensao", F, HIST_C, ("revisar", "base-e-dimensao"), id="C"),
        pytest.param("conjunto-gerado", T, BASE, ("avancar", "aplicacoes"), id="D"),
    ],
)
def test_scenarios(
    target: str, correct: bool, history: dict[str, list[bool]], expected: tuple[str, str]
) -> None:
    kind, concept, _reason = ref.recommend(target, correct, history, concepts, prereqs, order)
    assert (kind, concept) == expected


def test_diagnostico_leaves_sem_dados() -> None:
    assert ref.mastery([T] * ref.DIAGNOSTICO_N).level != "sem_dados"
    assert ref.mastery([T] * (ref.DIAGNOSTICO_N - 1)).level == "sem_dados"
