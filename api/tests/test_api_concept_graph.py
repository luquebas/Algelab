"""Validação do grafo de conceitos (sem banco)."""

from pathlib import Path
from typing import Any

import pytest
import yaml

from app.services.concept_graph import GraphError, load_concepts, parse_concepts, validate_graph

CONCEPTS_YAML = Path(__file__).resolve().parents[2] / "content" / "concepts.yaml"


def concept(
    slug: str, ordem: int, prereqs: list[str] | None = None, **extra: Any
) -> dict[str, Any]:
    return {
        "slug": slug,
        "titulo": slug,
        "bloco": 1,
        "ordem": ordem,
        "nota": "Aulas_ALGELIN/01",
        "prereqs": [{"slug": p, "peso": 1.0} for p in prereqs or []],
        **extra,
    }


def test_real_graph_is_valid_and_ordered() -> None:
    specs = load_concepts(CONCEPTS_YAML)
    raw = yaml.safe_load(CONCEPTS_YAML.read_text(encoding="utf-8"))["concepts"]
    assert len(specs) == len(raw)
    order = validate_graph(specs)
    position = {slug: i for i, slug in enumerate(order)}
    for c in specs:
        for p in c.prereqs:
            assert position[p.slug] < position[c.slug]


def test_valid_small_graph() -> None:
    specs = parse_concepts({"concepts": [concept("b", 2, ["a"]), concept("a", 1)]})
    assert validate_graph(specs) == ["a", "b"]


@pytest.mark.parametrize(
    ("concepts", "message"),
    [
        ([concept("a", 1, ["x"])], "pré-requisito inexistente x"),
        ([concept("a", 2), concept("b", 1, ["a"])], "ordem inconsistente"),
        ([concept("a", 1, ["b"]), concept("b", 2, ["a"])], "ciclo"),
        ([concept("a", 1), concept("a", 2)], "slug repetido"),
        ([concept("a", 1), concept("b", 1)], "ordem repetido"),
        (
            [concept("a", 1, algoritmo="rref"), concept("b", 2, algoritmo="rref")],
            "algoritmo repetido",
        ),
        ([concept("a", 1), concept("b", 2, ["a", "a"])], "pré-requisito repetido"),
    ],
)
def test_invalid_graphs(concepts: list[dict[str, Any]], message: str) -> None:
    with pytest.raises(GraphError, match=message):
        parse_concepts({"concepts": concepts})


@pytest.mark.parametrize(
    "data",
    [
        None,
        {"conceitos": []},
        {"concepts": [concept("A maiúsculo", 1)]},
        {"concepts": [concept("a", 1, campo_extra=1)]},
        {"concepts": [{**concept("a", 1), "prereqs": [{"slug": "b", "peso": 2}]}]},
    ],
)
def test_invalid_schema(data: Any) -> None:
    with pytest.raises(GraphError):
        parse_concepts(data)
