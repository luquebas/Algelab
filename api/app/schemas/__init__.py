"""Schemas Pydantic de entrada e saída da API."""

import uuid
from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    email: EmailStr
    nome: str = Field(min_length=1, max_length=120)
    senha: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    nome: str
    created_at: datetime


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ConceptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    slug: str
    titulo: str
    bloco: int
    ordem: int
    nota: str
    algoritmo: str | None
    gerador: bool = False  # há gerador de exercícios para este conceito


class EdgeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    prereq_slug: str
    concept_slug: str
    peso: float


class GraphOut(BaseModel):
    nodes: list[ConceptOut]
    edges: list[EdgeOut]
    order: list[str]


class ExerciseOut(BaseModel):
    """Nunca inclui ``resposta`` (o gabarito)."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    concept_slug: str
    dificuldade: int
    tipo: str
    enunciado_md: str
    enunciado: dict[str, Any] | None
    origem: str
    fonte: dict[str, Any] | None


class LabLinkOut(BaseModel):
    """Algoritmo do laboratório e o corpo de ``POST /lab/{algoritmo}`` que resolve o exercício."""

    algoritmo: str
    input: dict[str, Any]


class SolutionOut(BaseModel):
    exercise_id: str
    resolucao_md: str  # gabarito em Markdown com LaTeX
    lab: LabLinkOut | None  # None: não há algoritmo equivalente no laboratório


class LabIn(BaseModel):
    """Entrada do laboratório; cada algoritmo usa só alguns campos (ver services/lab.py).

    - ``matrix``: escalonamento, rref, posto, inversa, núcleo e imagem e a ``[T]`` canônica
      da matriz de uma TL;
    - ``vectors`` (+ ``w``): combinação linear, teste LI, base e dimensão;
    - ``partida``/``chegada``: bases da matriz de uma TL (sem ``matrix``: mudança de base);
    - ``s``/``t``: as matrizes de ``S`` e ``T`` na composição ``S∘T``.
    """

    matrix: dict[str, Any] | None = None
    vectors: list[list[Any]] | None = None
    w: list[Any] | None = None
    partida: list[list[Any]] | None = None
    chegada: list[list[Any]] | None = None
    s: dict[str, Any] | None = None
    t: dict[str, Any] | None = None


class AttemptIn(BaseModel):
    exercise_id: str = Field(min_length=1, max_length=100)
    resposta: dict[str, Any]
    duracao_s: int | None = Field(default=None, ge=0, le=86_400)
    dicas_usadas: int = Field(default=0, ge=0, le=100)


class RecommendationOut(BaseModel):
    """Recomendação registrada (ver docs/recomendacao.md, seção 2)."""

    id: int
    kind: Literal["voltar", "diagnosticar", "revisar", "avancar"]
    concept_slug: str
    titulo: str
    reason: str
    dificuldade: int | None  # dificuldade sugerida dos exercícios
    quantidade: int | None  # quantos exercícios fazer (DIAGNOSTICAR)
    created_at: datetime
    aceita: bool | None


class RecommendationsOut(BaseModel):
    atual: RecommendationOut
    historico: list[RecommendationOut]  # mais recentes primeiro (inclui a atual)


class RecommendationAnswer(BaseModel):
    aceita: bool


class AttemptOut(BaseModel):
    id: int
    exercise_id: str
    concept_slug: str
    correto: bool
    nota_parcial: float | None
    autoavaliada: bool
    feedback: str
    error_step: int | None
    error_concept: str | None
    created_at: datetime
    recomendacao: RecommendationOut


class ConceptProgressOut(BaseModel):
    """Acerto e domínio do usuário num conceito (ver docs/recomendacao.md, seção 1)."""

    slug: str
    titulo: str
    bloco: int
    ordem: int
    tentativas: int
    acertos: int
    score: float
    evidence: float
    level: str  # sem_dados | fraco | em_progresso | dominado


class LessonCompletionOut(BaseModel):
    """Aula concluída e os conceitos que ela ensina (para a recomendação)."""

    aula: int
    concluida_em: datetime
    conceitos: list[str]
