"""Recomendações do usuário: ``/me/recommendations``. Cada um só vê e responde as próprias."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.deps import CurrentUser, SessionDep
from app.models import Recommendation
from app.recommendation.service import current_recommendation, to_out
from app.schemas import RecommendationAnswer, RecommendationOut, RecommendationsOut

router = APIRouter(prefix="/me/recommendations", tags=["recommendations"])

HISTORY = 20


@router.get("", response_model=RecommendationsOut)
async def recommendations(user: CurrentUser, session: SessionDep) -> RecommendationsOut:
    """A recomendação de agora (a partir da última tentativa) e as últimas registradas."""
    atual = await current_recommendation(session, user.id)
    await session.commit()
    rows = await session.scalars(
        select(Recommendation)
        .where(Recommendation.user_id == user.id)
        .order_by(Recommendation.created_at.desc(), Recommendation.id.desc())
        .limit(HISTORY)
    )
    return RecommendationsOut(
        atual=await to_out(session, atual),
        historico=[await to_out(session, r) for r in rows],
    )


@router.put("/{rec_id}", response_model=RecommendationOut)
async def answer(
    rec_id: int, data: RecommendationAnswer, user: CurrentUser, session: SessionDep
) -> RecommendationOut:
    """Registra se o usuário seguiu a recomendação (para avaliar o recomendador)."""
    rec = await session.get(Recommendation, rec_id)
    if rec is None or rec.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Recomendação não encontrada")
    rec.aceita = data.aceita
    await session.commit()
    return await to_out(session, rec)
