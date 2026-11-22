"""Domínio por conceito (``docs/recomendacao.md``, seção 1).

Para as tentativas de um usuário num conceito, a k-ésima mais recente pesa ``DECAY**k``::

    score    = (Σ pesos dos acertos + PRIOR × PRIOR_N) / (Σ pesos + PRIOR_N)
    evidence = Σ pesos

``mastery`` é derivado de ``attempts``: ``refresh_mastery`` recalcula um conceito a partir
das tentativas (nunca acumula), então recalcular tudo do zero dá o mesmo resultado.
"""

from __future__ import annotations

import uuid
from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attempt, Mastery
from app.recommendation.params import DECAY, DOMINADO, FRACO, MIN_EVIDENCE, PRIOR, PRIOR_N


@dataclass(frozen=True)
class MasteryValue:
    score: float
    evidence: float

    @property
    def level(self) -> str:
        if self.evidence < MIN_EVIDENCE:
            return "sem_dados"
        if self.score < FRACO:
            return "fraco"
        if self.score < DOMINADO:
            return "em_progresso"
        return "dominado"


NO_DATA = MasteryValue(PRIOR, 0.0)


def compute_mastery(results: Sequence[bool]) -> MasteryValue:
    """``results`` em ordem cronológica (a mais antiga primeiro)."""
    n = len(results)
    weights = [DECAY ** (n - 1 - i) for i in range(n)]
    hits = sum(w for w, ok in zip(weights, results, strict=True) if ok)
    evidence = sum(weights)
    return MasteryValue((hits + PRIOR * PRIOR_N) / (evidence + PRIOR_N), evidence)


async def refresh_mastery(session: AsyncSession, user_id: uuid.UUID, concept: str) -> MasteryValue:
    """Recalcula e grava o domínio de ``concept`` a partir das tentativas (sem commit)."""
    results = list(
        await session.scalars(
            select(Attempt.correto)
            .where(Attempt.user_id == user_id, Attempt.concept_slug == concept)
            .order_by(Attempt.created_at, Attempt.id)
        )
    )
    value = compute_mastery(results)
    values = {
        "user_id": user_id,
        "concept_slug": concept,
        "score": value.score,
        "evidence": value.evidence,
        "level": value.level,
    }
    stmt = insert(Mastery).values(**values)
    await session.execute(
        stmt.on_conflict_do_update(
            index_elements=[Mastery.user_id, Mastery.concept_slug],
            set_={
                "score": stmt.excluded.score,
                "evidence": stmt.excluded.evidence,
                "level": stmt.excluded.level,
                "updated_at": func.now(),
            },
        )
    )
    return value


async def rebuild_all(session: AsyncSession) -> int:
    """Recalcula ``mastery`` de todos os pares (usuário, conceito) com tentativas e faz
    commit. Devolve quantos pares foram recalculados."""
    pairs = (await session.execute(select(Attempt.user_id, Attempt.concept_slug).distinct())).all()
    for user_id, concept in pairs:
        await refresh_mastery(session, user_id, concept)
    await session.commit()
    return len(pairs)
