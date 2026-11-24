"""Domínio por conceito (``docs/recomendacao.md``, seção 1).

Para as tentativas de um usuário num conceito, a k-ésima mais recente pesa ``DECAY**k``::

    score    = (Σ pesos dos acertos + PRIOR × PRIOR_N) / (Σ pesos + PRIOR_N)
    evidence = Σ pesos

Questão aberta (autoavaliada: o próprio aluno diz se acertou) pesa ``AUTOAVALIADA_PESO``
vezes uma corrigida no servidor, porque é evidência mais fraca.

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
from app.recommendation.params import (
    AUTOAVALIADA_PESO,
    DECAY,
    DOMINADO,
    FRACO,
    MIN_EVIDENCE,
    PRIOR,
    PRIOR_N,
)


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


def compute_mastery(
    results: Sequence[bool], strengths: Sequence[float] | None = None
) -> MasteryValue:
    """``results`` em ordem cronológica (a mais antiga primeiro). ``strengths`` multiplica o
    peso de cada tentativa (1 para corrigida no servidor; padrão: todas 1)."""
    n = len(results)
    if strengths is None:
        strengths = [1.0] * n
    weights = [s * DECAY ** (n - 1 - i) for i, s in enumerate(strengths)]
    hits = sum(w for w, ok in zip(weights, results, strict=True) if ok)
    evidence = sum(weights)
    return MasteryValue((hits + PRIOR * PRIOR_N) / (evidence + PRIOR_N), evidence)


async def refresh_mastery(session: AsyncSession, user_id: uuid.UUID, concept: str) -> MasteryValue:
    """Recalcula e grava o domínio de ``concept`` a partir das tentativas (sem commit)."""
    rows = (
        await session.execute(
            select(Attempt.correto, Attempt.autoavaliada)
            .where(Attempt.user_id == user_id, Attempt.concept_slug == concept)
            .order_by(Attempt.created_at, Attempt.id)
        )
    ).all()
    value = compute_mastery(
        [ok for ok, _ in rows], [AUTOAVALIADA_PESO if auto else 1.0 for _, auto in rows]
    )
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
