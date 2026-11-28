from fastapi import APIRouter, HTTPException, status

from app.deps import CurrentUser, SessionDep
from app.models import Exercise
from app.schemas import LabLinkOut, SolutionOut
from app.services.solutions import solve_exercise

router = APIRouter(prefix="/exercises", tags=["exercises"])


@router.get("/{exercise_id}/resolucao", response_model=SolutionOut)
async def solution(exercise_id: str, _: CurrentUser, session: SessionDep) -> SolutionOut:
    """Gabarito do exercício e, se houver, a entrada do laboratório que o resolve passo a
    passo. Só com login; questões abertas não têm resolução (as listas não trazem)."""
    exercise = await session.get(Exercise, exercise_id)
    if exercise is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Exercício não encontrado")
    if exercise.tipo == "aberta" or exercise.enunciado is None:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Questão aberta: as listas não trazem a resolução",
        )
    s = solve_exercise(exercise.enunciado)
    lab = None if s.lab is None else LabLinkOut(algoritmo=s.lab.algoritmo, input=s.lab.input)
    return SolutionOut(exercise_id=exercise.id, resolucao_md=s.resolucao_md, lab=lab)
