"""Sincroniza ``content/concepts.yaml`` com as tabelas ``concepts`` e ``concept_edges``.

Uso: ``uv run python -m app.seed content/concepts.yaml``

Valida o grafo antes de tocar no banco e faz tudo numa transação: conceitos novos são
inseridos, os existentes são atualizados, as arestas são substituídas e os conceitos que
saíram do YAML são removidos (falha se algum ainda é usado por exercícios ou tentativas).
"""

from __future__ import annotations

import asyncio
import sys
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine, get_sessionmaker
from app.models import Concept, ConceptEdge
from app.services.concept_graph import ConceptSpec, GraphError, load_concepts


@dataclass(frozen=True)
class SeedReport:
    concepts: int
    edges: int
    removed: tuple[str, ...]


async def seed_concepts(session: AsyncSession, specs: list[ConceptSpec]) -> SeedReport:
    """Aplica ``specs`` (já validados) ao banco e faz commit."""
    slugs = [c.slug for c in specs]
    removed = tuple(await session.scalars(select(Concept.slug).where(Concept.slug.not_in(slugs))))
    try:
        await session.execute(delete(ConceptEdge))
        if removed:
            await session.execute(delete(Concept).where(Concept.slug.in_(removed)))
        # Evita colisão no UNIQUE(ordem) e UNIQUE(algoritmo) ao trocar valores entre conceitos.
        await session.execute(update(Concept).values(ordem=-Concept.ordem, algoritmo=None))
        for c in specs:
            values = c.model_dump(exclude={"prereqs"})
            stmt = insert(Concept).values(**values)
            await session.execute(
                stmt.on_conflict_do_update(
                    index_elements=[Concept.slug],
                    set_={k: stmt.excluded[k] for k in values if k != "slug"},
                )
            )
        edges = [
            {"prereq_slug": p.slug, "concept_slug": c.slug, "peso": p.peso}
            for c in specs
            for p in c.prereqs
        ]
        if edges:
            await session.execute(insert(ConceptEdge).values(edges))
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise GraphError(
            f"não foi possível remover {', '.join(removed)}: ainda há exercícios ou tentativas "
            "ligados a esses conceitos"
        ) from exc
    return SeedReport(len(specs), len(edges), removed)


async def _main(path: Path) -> SeedReport:
    specs = load_concepts(path)
    try:
        async with get_sessionmaker()() as session:
            return await seed_concepts(session, specs)
    finally:
        await get_engine().dispose()


def main(argv: list[str]) -> int:
    if len(argv) != 2:
        print("uso: python -m app.seed content/concepts.yaml", file=sys.stderr)
        return 2
    try:
        report = asyncio.run(_main(Path(argv[1])))
    except GraphError as exc:
        print(f"seed recusado: {exc}", file=sys.stderr)
        return 1
    print(f"{report.concepts} conceitos e {report.edges} arestas sincronizados.")
    if report.removed:
        print(f"Removidos: {', '.join(report.removed)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
