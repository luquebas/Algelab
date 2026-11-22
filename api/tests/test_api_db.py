"""Migrações, append-only e seed contra o Postgres de teste."""

import uuid
from pathlib import Path

import pytest
from alembic.autogenerate import compare_metadata
from alembic.runtime.migration import MigrationContext
from sqlalchemy import Connection, func, select, text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attempt, Base, Concept, ConceptEdge, Exercise, User
from app.seed import main as seed_main
from app.seed import seed_concepts
from app.services.concept_graph import GraphError, load_concepts, parse_concepts

CONCEPTS_YAML = Path(__file__).resolve().parents[2] / "content" / "concepts.yaml"


def _diff(conn: Connection) -> list[object]:
    return list(compare_metadata(MigrationContext.configure(conn), Base.metadata))


async def test_migrations_match_models(session: AsyncSession) -> None:
    conn = await session.connection()
    assert await conn.run_sync(_diff) == []


async def _attempt(session: AsyncSession) -> Attempt:
    await seed_concepts(session, load_concepts(CONCEPTS_YAML))
    user = User(email="a@example.com", nome="A", password_hash="x")
    exercise = Exercise(
        id="t-1",
        concept_slug="rref",
        dificuldade=1,
        tipo="computavel",
        enunciado_md="?",
        origem="gerado",
    )
    session.add_all([user, exercise])
    await session.flush()
    attempt = Attempt(
        user_id=user.id, exercise_id="t-1", concept_slug="rref", resposta={}, correto=True
    )
    session.add(attempt)
    await session.commit()
    return attempt


@pytest.mark.parametrize(
    "statement", ["UPDATE attempts SET correto = false", "DELETE FROM attempts"]
)
async def test_attempts_is_append_only(session: AsyncSession, statement: str) -> None:
    await _attempt(session)
    with pytest.raises(DBAPIError, match="append-only"):
        await session.execute(text(statement))
    await session.rollback()
    assert await session.scalar(select(func.count()).select_from(Attempt)) == 1


async def test_attempt_defaults(session: AsyncSession) -> None:
    attempt = await _attempt(session)
    await session.refresh(attempt)
    assert attempt.dicas_usadas == 0
    assert attempt.autoavaliada is False
    assert attempt.created_at is not None
    assert isinstance(attempt.user_id, uuid.UUID)


async def test_seed_real_graph_and_is_idempotent(session: AsyncSession) -> None:
    specs = load_concepts(CONCEPTS_YAML)
    n_edges = sum(len(c.prereqs) for c in specs)
    for _ in range(2):
        report = await seed_concepts(session, specs)
        assert (report.concepts, report.edges, report.removed) == (len(specs), n_edges, ())
    assert await session.scalar(select(func.count()).select_from(Concept)) == len(specs)
    assert await session.scalar(select(func.count()).select_from(ConceptEdge)) == n_edges
    rref = await session.get(Concept, "rref")
    assert rref is not None and rref.algoritmo == "rref"


def _graph(*concepts: tuple[str, int, list[str]]) -> dict[str, object]:
    return {
        "concepts": [
            {
                "slug": s,
                "titulo": s.upper(),
                "bloco": 1,
                "ordem": o,
                "nota": "n",
                "prereqs": [{"slug": p, "peso": 1.0} for p in ps],
            }
            for s, o, ps in concepts
        ]
    }


async def test_seed_updates_swaps_order_and_removes(session: AsyncSession) -> None:
    await seed_concepts(
        session, parse_concepts(_graph(("a", 1, []), ("b", 2, []), ("c", 3, ["a"])))
    )
    # Troca a ordem de a e b (colidiria no UNIQUE sem o passo intermediário) e remove c.
    report = await seed_concepts(session, parse_concepts(_graph(("b", 1, []), ("a", 2, ["b"]))))
    assert report.removed == ("c",)
    ordens = {s: o for s, o in (await session.execute(select(Concept.slug, Concept.ordem))).all()}
    assert ordens == {"a": 2, "b": 1}
    edges = (await session.execute(select(ConceptEdge.prereq_slug, ConceptEdge.concept_slug))).all()
    assert [tuple(e) for e in edges] == [("b", "a")]


async def test_seed_refuses_removing_used_concept(session: AsyncSession) -> None:
    await _attempt(session)
    with pytest.raises(GraphError, match="rref"):
        await seed_concepts(session, parse_concepts(_graph(("a", 1, []))))
    assert await session.get(Concept, "rref") is not None


def test_seed_cli_rejects_invalid_graph(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    bad = tmp_path / "concepts.yaml"
    bad.write_text(
        "concepts:\n  - {slug: a, titulo: A, bloco: 1, ordem: 1, nota: n,"
        " prereqs: [{slug: x, peso: 1.0}]}\n",
        encoding="utf-8",
    )
    assert seed_main(["seed", str(bad)]) == 1
    assert "pré-requisito inexistente x" in capsys.readouterr().err
    assert seed_main(["seed"]) == 2


def test_seed_cli_real_graph(database_url: str, capsys: pytest.CaptureFixture[str]) -> None:
    assert seed_main(["seed", str(CONCEPTS_YAML)]) == 0
    assert "conceitos" in capsys.readouterr().out
