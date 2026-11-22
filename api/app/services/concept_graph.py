"""Leitura e validação de ``content/concepts.yaml`` (regras do seed)."""

from __future__ import annotations

from collections import Counter
from graphlib import CycleError, TopologicalSorter
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

SLUG = r"^[a-z0-9]+(-[a-z0-9]+)*$"


class GraphError(ValueError):
    """O grafo de conceitos viola uma regra do seed."""


class PrereqSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    slug: str = Field(pattern=SLUG)
    peso: float = Field(gt=0, le=1)


class ConceptSpec(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    slug: str = Field(pattern=SLUG, max_length=64)
    titulo: str = Field(min_length=1, max_length=200)
    bloco: int = Field(ge=1)
    ordem: int = Field(ge=1)
    nota: str = Field(min_length=1, max_length=300)
    algoritmo: str | None = Field(default=None, pattern=SLUG, max_length=64)
    prereqs: tuple[PrereqSpec, ...] = ()


def _duplicates(values: list[Any]) -> list[Any]:
    return sorted(v for v, n in Counter(values).items() if n > 1)


def validate_graph(specs: list[ConceptSpec]) -> list[str]:
    """Valida o grafo e devolve os slugs em ordem do curso (que é topológica).

    Falha se houver slug, ``ordem`` ou ``algoritmo`` repetido, pré-requisito inexistente
    ou repetido, pré-requisito com ``ordem`` maior ou igual à do conceito, ou ciclo.
    """
    errors: list[str] = []
    by_slug = {c.slug: c for c in specs}
    unique: list[tuple[str, list[Any]]] = [
        ("slug", [c.slug for c in specs]),
        ("ordem", [c.ordem for c in specs]),
        ("algoritmo", [c.algoritmo for c in specs if c.algoritmo]),
    ]
    for label, values in unique:
        if dup := _duplicates(values):
            errors.append(f"{label} repetido: {', '.join(map(str, dup))}")
    for c in specs:
        if dup := _duplicates([p.slug for p in c.prereqs]):
            errors.append(f"{c.slug}: pré-requisito repetido {', '.join(dup)}")
        for p in c.prereqs:
            prereq = by_slug.get(p.slug)
            if prereq is None:
                errors.append(f"{c.slug}: pré-requisito inexistente {p.slug}")
            elif prereq.ordem >= c.ordem:
                errors.append(
                    f"ordem inconsistente: {p.slug} ({prereq.ordem}) → {c.slug} ({c.ordem})"
                )
    try:
        graph = {c.slug: {p.slug for p in c.prereqs if p.slug in by_slug} for c in specs}
        tuple(TopologicalSorter(graph).static_order())
    except CycleError as exc:
        errors.append(f"ciclo: {' → '.join(exc.args[1])}")
    if errors:
        raise GraphError("; ".join(errors))
    return [c.slug for c in sorted(specs, key=lambda c: c.ordem)]


def parse_concepts(data: Any) -> list[ConceptSpec]:
    """Converte o conteúdo do YAML e valida o grafo."""
    if not isinstance(data, dict) or not isinstance(data.get("concepts"), list):
        raise GraphError("o arquivo precisa ter uma lista 'concepts'")
    try:
        specs = [ConceptSpec.model_validate(c) for c in data["concepts"]]
    except ValidationError as exc:
        raise GraphError(f"conceito inválido: {exc}") from exc
    validate_graph(specs)
    return specs


def load_concepts(path: str | Path) -> list[ConceptSpec]:
    with Path(path).open(encoding="utf-8") as f:
        return parse_concepts(yaml.safe_load(f))
