import secrets
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert

from app.deps import CurrentUser, SessionDep
from app.models import Concept, ConceptEdge, Exercise
from app.schemas import ConceptOut, EdgeOut, ExerciseOut, GraphOut
from app.services.generator import GENERATED_OPS, generate

router = APIRouter(prefix="/concepts", tags=["concepts"])


def _concept_out(c: Concept) -> ConceptOut:
    return ConceptOut.model_validate(c).model_copy(update={"gerador": c.slug in GENERATED_OPS})


@router.get("", response_model=list[ConceptOut])
async def list_concepts(session: SessionDep) -> list[ConceptOut]:
    return [_concept_out(c) for c in await session.scalars(select(Concept).order_by(Concept.ordem))]


@router.get("/graph", response_model=GraphOut)
async def graph(session: SessionDep) -> GraphOut:
    """Nós, arestas (pré-requisito → conceito) e a ordem do curso, que é topológica."""
    concepts = list(await session.scalars(select(Concept).order_by(Concept.ordem)))
    edges = await session.scalars(
        select(ConceptEdge).order_by(ConceptEdge.concept_slug, ConceptEdge.prereq_slug)
    )
    return GraphOut(
        nodes=[_concept_out(c) for c in concepts],
        edges=[EdgeOut.model_validate(e) for e in edges],
        order=[c.slug for c in concepts],
    )


@router.get("/{slug}/exercises", response_model=list[ExerciseOut])
async def list_exercises(
    slug: str,
    session: SessionDep,
    dificuldade: Annotated[int | None, Query(ge=1, le=3)] = None,
    origem: Literal["vault", "gerado"] | None = None,
) -> list[Exercise]:
    if await session.get(Concept, slug) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Conceito não encontrado")
    query = select(Exercise).where(Exercise.concept_slug == slug)
    if dificuldade is not None:
        query = query.where(Exercise.dificuldade == dificuldade)
    if origem is not None:
        query = query.where(Exercise.origem == origem)
    return list(await session.scalars(query.order_by(Exercise.dificuldade, Exercise.id)))


@router.post(
    "/{slug}/exercises/gerar", response_model=ExerciseOut, status_code=status.HTTP_201_CREATED
)
async def generate_exercise(
    slug: str,
    _: CurrentUser,  # só usuários logados geram (grava no banco)
    session: SessionDep,
    dificuldade: Annotated[int, Query(ge=1, le=3)] = 1,
    seed: Annotated[int | None, Query(ge=0, lt=2**31)] = None,
) -> Exercise:
    """Gera (e grava) um exercício novo do conceito. A mesma semente gera o mesmo exercício,
    que é reaproveitado em vez de duplicado."""
    if await session.get(Concept, slug) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Conceito não encontrado")
    if slug not in GENERATED_OPS:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Este conceito ainda não tem gerador de exercícios",
        )
    g = generate(slug, dificuldade, secrets.randbelow(2**31) if seed is None else seed)
    await session.execute(
        insert(Exercise)
        .values(
            id=g.id,
            concept_slug=g.concept_slug,
            dificuldade=g.dificuldade,
            tipo="computavel",
            enunciado_md=g.enunciado_md,
            enunciado=g.enunciado,
            resposta=g.resposta,
            origem="gerado",
            fonte=None,
            seed_gerador=g.seed,
        )
        .on_conflict_do_nothing(index_elements=[Exercise.id])
    )
    await session.commit()
    exercise = await session.get(Exercise, g.id)
    assert exercise is not None
    return exercise
