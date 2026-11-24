"""Recomendação com banco: lê grafo e domínio, aplica ``engine.recommend`` e grava o log.

Toda recomendação mostrada ao usuário fica em ``recommendations`` (com ``aceita``
preenchido depois), para avaliar o recomendador.
"""

from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attempt, Concept, ConceptEdge, Exercise, Mastery, Recommendation
from app.recommendation.engine import ConceptGraph, ConceptNode, Suggestion, recommend
from app.recommendation.mastery import MasteryValue
from app.recommendation.params import DIAGNOSTICO_N
from app.schemas import RecommendationOut


async def load_graph(session: AsyncSession) -> ConceptGraph:
    concepts = {
        c.slug: ConceptNode(c.titulo, c.ordem) for c in await session.scalars(select(Concept))
    }
    prereqs: dict[str, dict[str, float]] = {slug: {} for slug in concepts}
    for e in await session.scalars(select(ConceptEdge)):
        prereqs[e.concept_slug][e.prereq_slug] = e.peso
    return ConceptGraph(concepts, prereqs)


async def user_mastery(session: AsyncSession, user_id: uuid.UUID) -> dict[str, MasteryValue]:
    rows = await session.scalars(select(Mastery).where(Mastery.user_id == user_id))
    return {m.concept_slug: MasteryValue(m.score, m.evidence) for m in rows}


async def to_out(session: AsyncSession, rec: Recommendation) -> RecommendationOut:
    titulo = await session.scalar(select(Concept.titulo).where(Concept.slug == rec.concept_slug))
    return RecommendationOut(
        id=rec.id,
        kind=rec.kind,  # type: ignore[arg-type]  # garantido pelo CHECK kind_valido
        concept_slug=rec.concept_slug,
        titulo=titulo or rec.concept_slug,
        reason=rec.reason,
        dificuldade=rec.dificuldade,
        quantidade=DIAGNOSTICO_N if rec.kind == "diagnosticar" else None,
        created_at=rec.created_at,
        aceita=rec.aceita,
    )


def _log(user_id: uuid.UUID, s: Suggestion, attempt_id: int | None) -> Recommendation:
    return Recommendation(
        user_id=user_id,
        kind=s.kind,
        concept_slug=s.concept,
        reason=s.reason,
        attempt_id=attempt_id,
        dificuldade=s.dificuldade,
    )


async def recommend_after_attempt(
    session: AsyncSession, attempt: Attempt, dificuldade: int
) -> Recommendation:
    """Recomendação depois de ``attempt`` (com ``mastery`` já recalculado). Sem commit."""
    graph = await load_graph(session)
    mastery = await user_mastery(session, attempt.user_id)
    s = recommend(graph, attempt.concept_slug, attempt.correto, mastery, dificuldade)
    rec = _log(attempt.user_id, s, attempt.id)
    session.add(rec)
    await session.flush()
    await session.refresh(rec)  # created_at vem do banco
    return rec


async def current_recommendation(session: AsyncSession, user_id: uuid.UUID) -> Recommendation:
    """Recomendação de agora, a partir da última tentativa (sem tentativas: fronteira).

    Só grava uma linha nova se ela difere da última recomendação registrada (tipo e
    conceito); senão devolve a última, para recarregar a página não inflar o log."""
    last = (
        await session.execute(
            select(Attempt, Exercise.dificuldade)
            .join(Exercise, Exercise.id == Attempt.exercise_id)
            .where(Attempt.user_id == user_id)
            .order_by(Attempt.created_at.desc(), Attempt.id.desc())
            .limit(1)
        )
    ).first()
    graph = await load_graph(session)
    mastery = await user_mastery(session, user_id)
    if last is None:
        s = recommend(graph, None, True, mastery)
    else:
        attempt, dificuldade = last
        s = recommend(graph, attempt.concept_slug, attempt.correto, mastery, dificuldade)

    previous = await session.scalar(
        select(Recommendation)
        .where(Recommendation.user_id == user_id)
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
        .limit(1)
    )
    if previous is not None and (previous.kind, previous.concept_slug) == (s.kind, s.concept):
        return previous
    rec = _log(user_id, s, None)
    session.add(rec)
    await session.flush()
    await session.refresh(rec)  # created_at vem do banco
    return rec
