"""Aulas concluídas pelo usuário: ``/me/aulas``. Cada um só vê e muda as próprias."""

from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Response, status
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import CurrentUser, SessionDep
from app.models import Concept, LessonCompletion
from app.schemas import LessonCompletionOut

router = APIRouter(prefix="/me/aulas", tags=["aulas"])

AulaPath = Annotated[int, Path(ge=1, le=99, description="Número da aula (frontmatter `aula`)")]


def lesson_prefix(aula: int) -> str:
    """Padrão LIKE do campo ``nota`` dos conceitos da aula: ``…/04 - …``."""
    return f"%/{aula:02d} - %"


async def _concepts_by_lesson(session: AsyncSession, aulas: list[int]) -> dict[int, list[str]]:
    out: dict[int, list[str]] = {a: [] for a in aulas}
    for a in aulas:
        out[a] = list(
            await session.scalars(
                select(Concept.slug)
                .where(Concept.nota.like(lesson_prefix(a)))
                .order_by(Concept.ordem)
            )
        )
    return out


@router.get("", response_model=list[LessonCompletionOut])
async def list_completed(user: CurrentUser, session: SessionDep) -> list[LessonCompletionOut]:
    rows = list(
        await session.scalars(
            select(LessonCompletion)
            .where(LessonCompletion.user_id == user.id)
            .order_by(LessonCompletion.aula)
        )
    )
    concepts = await _concepts_by_lesson(session, [r.aula for r in rows])
    return [
        LessonCompletionOut(aula=r.aula, concluida_em=r.created_at, conceitos=concepts[r.aula])
        for r in rows
    ]


@router.put("/{aula}", response_model=LessonCompletionOut)
async def mark_completed(
    aula: AulaPath, user: CurrentUser, session: SessionDep
) -> LessonCompletionOut:
    """Marca a aula como concluída. Idempotente: marcar de novo mantém a data original."""
    concepts = (await _concepts_by_lesson(session, [aula]))[aula]
    if not concepts:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Aula não encontrada")
    await session.execute(
        insert(LessonCompletion)
        .values(user_id=user.id, aula=aula)
        .on_conflict_do_nothing(index_elements=[LessonCompletion.user_id, LessonCompletion.aula])
    )
    await session.commit()
    row = await session.get(LessonCompletion, (user.id, aula))
    assert row is not None
    return LessonCompletionOut(aula=aula, concluida_em=row.created_at, conceitos=concepts)


@router.delete("/{aula}", status_code=status.HTTP_204_NO_CONTENT)
async def unmark_completed(aula: AulaPath, user: CurrentUser, session: SessionDep) -> Response:
    """Desmarca a aula. Idempotente: desmarcar o que não estava marcado não é erro."""
    await session.execute(
        delete(LessonCompletion).where(
            LessonCompletion.user_id == user.id, LessonCompletion.aula == aula
        )
    )
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
