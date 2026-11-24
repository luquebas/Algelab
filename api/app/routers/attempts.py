from fastapi import APIRouter, HTTPException, status

from app.deps import CurrentUser, SessionDep
from app.models import Attempt, Exercise
from app.recommendation.mastery import refresh_mastery
from app.recommendation.service import recommend_after_attempt, to_out
from app.schemas import AttemptIn, AttemptOut
from app.services.grading import grade, grade_self_assessment

router = APIRouter(tags=["attempts"])


@router.post("/attempts", response_model=AttemptOut, status_code=status.HTTP_201_CREATED)
async def create_attempt(data: AttemptIn, user: CurrentUser, session: SessionDep) -> AttemptOut:
    """Corrige no servidor, grava a tentativa (append-only), recalcula o domínio do conceito
    e devolve a recomendação seguinte (também gravada em ``recommendations``)."""
    exercise = await session.get(Exercise, data.exercise_id)
    if exercise is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Exercício não encontrado")

    if exercise.tipo == "aberta":
        result = grade_self_assessment(data.resposta)
    elif exercise.enunciado is None:
        raise HTTPException(
            status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Exercício sem enunciado estruturado"
        )
    else:
        result = grade(exercise.enunciado, data.resposta)

    attempt = Attempt(
        user_id=user.id,
        exercise_id=exercise.id,
        concept_slug=exercise.concept_slug,
        resposta=data.resposta,
        correto=result.correto,
        nota_parcial=result.nota_parcial,
        error_step=result.error_step,
        error_concept=result.error_concept,
        duracao_s=data.duracao_s,
        dicas_usadas=data.dicas_usadas,
        autoavaliada=exercise.tipo == "aberta",
    )
    session.add(attempt)
    await session.flush()
    # mastery é derivado: recalculado a partir das tentativas, na mesma transação.
    await refresh_mastery(session, user.id, exercise.concept_slug)
    await session.refresh(attempt)
    rec = await recommend_after_attempt(session, attempt, exercise.dificuldade)
    await session.commit()
    recomendacao = await to_out(session, rec)
    return AttemptOut(
        id=attempt.id,
        exercise_id=attempt.exercise_id,
        concept_slug=attempt.concept_slug,
        correto=attempt.correto,
        nota_parcial=attempt.nota_parcial,
        autoavaliada=attempt.autoavaliada,
        feedback=result.feedback,
        error_step=attempt.error_step,
        error_concept=attempt.error_concept,
        created_at=attempt.created_at,
        recomendacao=recomendacao,
    )
