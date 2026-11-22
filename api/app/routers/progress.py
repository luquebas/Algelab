from fastapi import APIRouter
from sqlalchemy import Integer, cast, func, select

from app.deps import CurrentUser, SessionDep
from app.models import Attempt, Concept, Mastery
from app.recommendation.mastery import NO_DATA
from app.schemas import ConceptProgressOut

router = APIRouter(prefix="/me", tags=["progress"])


@router.get("/progress", response_model=list[ConceptProgressOut])
async def progress(user: CurrentUser, session: SessionDep) -> list[ConceptProgressOut]:
    """Todos os conceitos, na ordem do curso, com o acerto e o domínio do usuário.

    Só lê as tentativas do próprio usuário; conceito sem tentativas aparece como
    ``sem_dados``."""
    counts = {
        slug: (total, hits)
        for slug, total, hits in await session.execute(
            select(
                Attempt.concept_slug,
                func.count(),
                func.coalesce(func.sum(cast(Attempt.correto, Integer)), 0),
            )
            .where(Attempt.user_id == user.id)
            .group_by(Attempt.concept_slug)
        )
    }
    mastery = {
        m.concept_slug: m
        for m in await session.scalars(select(Mastery).where(Mastery.user_id == user.id))
    }
    out = []
    for c in await session.scalars(select(Concept).order_by(Concept.ordem)):
        total, hits = counts.get(c.slug, (0, 0))
        m = mastery.get(c.slug)
        out.append(
            ConceptProgressOut(
                slug=c.slug,
                titulo=c.titulo,
                bloco=c.bloco,
                ordem=c.ordem,
                tentativas=total,
                acertos=hits,
                score=m.score if m else NO_DATA.score,
                evidence=m.evidence if m else NO_DATA.evidence,
                level=m.level if m else NO_DATA.level,
            )
        )
    return out
