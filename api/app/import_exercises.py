"""Importa as listas do vault para a tabela ``exercises`` (``origem = "vault"``).

Uso: ``uv run python -m app.import_exercises "$VAULT_PATH/Exercicios_ALGELIN" content/listas``

- Aceita várias pastas: as listas do vault e as transcritas no repositório (``content/listas``,
  listas que por enquanto só existem em PDF no vault). Importe sempre todas juntas: um
  exercício que não está em nenhuma pasta é tratado como removido.
- Só lê o vault; nunca escreve nele.
- Importa todas as listas, publicadas ou não.
- Tudo numa transação: lê todas as listas antes de tocar no banco; se uma falhar, nada muda.
- Reimportar atualiza os exercícios pelo ``id`` (``lista1-2019-q4b``), sem duplicar.
- Um exercício que saiu da lista é removido se ninguém tentou resolvê-lo; se já tem
  tentativas, fica no banco (``attempts`` é append-only) e aparece no relatório.
"""

from __future__ import annotations

import asyncio
import sys
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import delete, exists, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_engine, get_sessionmaker
from app.models import Attempt, Concept, Exercise, ExerciseConcept
from app.services.vault_lists import ExerciseSpec, VaultListError, build_exercises, parse_list


@dataclass(frozen=True)
class ImportReport:
    lists: int
    computaveis: int
    abertas: int
    removed: tuple[str, ...]
    kept_with_attempts: tuple[str, ...]


def read_lists(
    folders: Path | Sequence[Path], concepts: list[tuple[str, str, int]]
) -> tuple[int, list[ExerciseSpec]]:
    """Lê e valida todas as listas de uma ou mais pastas. ``concepts``: (slug, nota, ordem)."""
    folders = [folders] if isinstance(folders, Path) else list(folders)
    files = sorted((f for folder in folders for f in folder.glob("*.md")), key=lambda f: f.name)
    if not files:
        raise VaultListError(f"nenhuma lista .md em {', '.join(map(str, folders))}")
    by_lesson: dict[str, list[str]] = defaultdict(list)
    for slug, nota, _ in sorted(concepts, key=lambda c: c[2]):
        by_lesson[nota.rsplit("/", 1)[-1]].append(slug)
    known = {slug for slug, _, _ in concepts}
    specs: list[ExerciseSpec] = []
    for f in files:
        vlist = parse_list(f.read_text(encoding="utf-8"), f.name)
        specs.extend(build_exercises(vlist, by_lesson, known))
    ids = [s.id for s in specs]
    dup = {i for i in ids if ids.count(i) > 1}
    if dup:
        raise VaultListError(f"ids repetidos entre listas: {', '.join(sorted(dup))}")
    return len(files), specs


async def import_specs(
    session: AsyncSession, n_lists: int, specs: list[ExerciseSpec]
) -> ImportReport:
    """Grava ``specs`` (exercícios do vault) e faz commit."""
    ids = [s.id for s in specs]
    for s in specs:
        values = {
            "id": s.id,
            "concept_slug": s.concept_slug,
            "dificuldade": s.dificuldade,
            "tipo": s.tipo,
            "enunciado_md": s.enunciado_md,
            "enunciado": s.enunciado,
            "resposta": s.resposta,
            "origem": "vault",
            "fonte": s.fonte,
            "seed_gerador": None,
        }
        stmt = insert(Exercise).values(**values)
        await session.execute(
            stmt.on_conflict_do_update(
                index_elements=[Exercise.id],
                set_={k: stmt.excluded[k] for k in values if k != "id"},
            )
        )
    await session.execute(delete(ExerciseConcept).where(ExerciseConcept.exercise_id.in_(ids)))
    secondary = [
        {"exercise_id": s.id, "concept_slug": slug, "peso": peso}
        for s in specs
        for slug, peso in s.secondary
    ]
    if secondary:
        await session.execute(insert(ExerciseConcept).values(secondary))

    gone = select(Exercise.id).where(Exercise.origem == "vault", Exercise.id.not_in(ids))
    has_attempts = exists().where(Attempt.exercise_id == Exercise.id)
    kept = tuple(await session.scalars(gone.where(has_attempts)))
    removed = tuple(await session.scalars(gone.where(~has_attempts)))
    if removed:
        await session.execute(delete(Exercise).where(Exercise.id.in_(removed)))
    await session.commit()
    return ImportReport(
        n_lists,
        sum(s.tipo == "computavel" for s in specs),
        sum(s.tipo == "aberta" for s in specs),
        removed,
        kept,
    )


async def _main(folders: list[Path]) -> ImportReport:
    try:
        async with get_sessionmaker()() as session:
            rows = (await session.execute(select(Concept.slug, Concept.nota, Concept.ordem))).all()
            if not rows:
                raise VaultListError("o banco não tem conceitos: rode o seed antes")
            n_lists, specs = read_lists(folders, [(r[0], r[1], r[2]) for r in rows])
            return await import_specs(session, n_lists, specs)
    finally:
        await get_engine().dispose()


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        uso = 'uso: python -m app.import_exercises "$VAULT_PATH/Exercicios_ALGELIN" [outras pastas]'
        print(uso, file=sys.stderr)
        return 2
    folders = [Path(a) for a in argv[1:]]
    for folder in folders:
        if not folder.is_dir():
            print(f"pasta não encontrada: {folder}", file=sys.stderr)
            return 2
    try:
        r = asyncio.run(_main(folders))
    except VaultListError as exc:
        print(f"importação recusada: {exc}", file=sys.stderr)
        return 1
    print(f"{r.lists} listas: {r.computaveis} exercícios computáveis e {r.abertas} abertos.")
    if r.removed:
        print(f"Removidos (saíram das listas): {', '.join(r.removed)}")
    if r.kept_with_attempts:
        print(
            "Saíram das listas, mas ficam no banco por já terem tentativas: "
            + ", ".join(r.kept_with_attempts)
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
