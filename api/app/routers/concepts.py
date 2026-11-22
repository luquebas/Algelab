from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select

from app.deps import SessionDep
from app.models import Concept, ConceptEdge, Exercise
from app.schemas import ConceptOut, EdgeOut, ExerciseOut, GraphOut

router = APIRouter(prefix="/concepts", tags=["concepts"])


@router.get("", response_model=list[ConceptOut])
async def list_concepts(session: SessionDep) -> list[Concept]:
    return list(await session.scalars(select(Concept).order_by(Concept.ordem)))


@router.get("/graph", response_model=GraphOut)
async def graph(session: SessionDep) -> GraphOut:
    """Nós, arestas (pré-requisito → conceito) e a ordem do curso, que é topológica."""
    concepts = list(await session.scalars(select(Concept).order_by(Concept.ordem)))
    edges = await session.scalars(
        select(ConceptEdge).order_by(ConceptEdge.concept_slug, ConceptEdge.prereq_slug)
    )
    return GraphOut(
        nodes=[ConceptOut.model_validate(c) for c in concepts],
        edges=[EdgeOut.model_validate(e) for e in edges],
        order=[c.slug for c in concepts],
    )


@router.get("/{slug}/exercises", response_model=list[ExerciseOut])
async def list_exercises(
    slug: str,
    session: SessionDep,
    dificuldade: Annotated[int | None, Query(ge=1, le=3)] = None,
) -> list[Exercise]:
    if await session.get(Concept, slug) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Conceito não encontrado")
    query = select(Exercise).where(Exercise.concept_slug == slug)
    if dificuldade is not None:
        query = query.where(Exercise.dificuldade == dificuldade)
    return list(await session.scalars(query.order_by(Exercise.dificuldade, Exercise.id)))
