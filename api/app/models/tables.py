"""Tabelas do banco (ver "Banco de dados" no CLAUDE.md)."""

import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import (
    BigInteger,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Identity,
    Index,
    Integer,
    SmallInteger,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base

EXERCISE_TIPOS = ("computavel", "aberta")
EXERCISE_ORIGENS = ("vault", "gerado")
MASTERY_LEVELS = ("sem_dados", "fraco", "em_progresso", "dominado")
RECOMMENDATION_KINDS = ("voltar", "diagnosticar", "revisar", "avancar")


def _in(column: str, values: tuple[str, ...]) -> str:
    return f"{column} IN ({', '.join(repr(v) for v in values)})"


def _now() -> Mapped[datetime]:
    return mapped_column(DateTime(timezone=True), server_default=func.now())


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    email: Mapped[str] = mapped_column(String(320), unique=True)  # sempre em minúsculas
    nome: Mapped[str] = mapped_column(String(120))
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = _now()


class Concept(Base):
    """Vem só do seed de ``content/concepts.yaml``."""

    __tablename__ = "concepts"

    slug: Mapped[str] = mapped_column(String(64), primary_key=True)
    titulo: Mapped[str] = mapped_column(String(200))
    bloco: Mapped[int] = mapped_column(SmallInteger)
    ordem: Mapped[int] = mapped_column(Integer, unique=True)
    nota: Mapped[str] = mapped_column(String(300))
    algoritmo: Mapped[str | None] = mapped_column(String(64), unique=True)


class ConceptEdge(Base):
    """Aresta prereq → concept do DAG."""

    __tablename__ = "concept_edges"
    __table_args__ = (
        CheckConstraint("peso > 0 AND peso <= 1", name="peso_range"),
        CheckConstraint("prereq_slug <> concept_slug", name="no_self_loop"),
    )

    prereq_slug: Mapped[str] = mapped_column(
        ForeignKey("concepts.slug", ondelete="CASCADE"), primary_key=True
    )
    concept_slug: Mapped[str] = mapped_column(
        ForeignKey("concepts.slug", ondelete="CASCADE"), primary_key=True
    )
    peso: Mapped[float] = mapped_column(Float)


class Exercise(Base):
    __tablename__ = "exercises"
    __table_args__ = (
        CheckConstraint("dificuldade BETWEEN 1 AND 3", name="dificuldade_range"),
        CheckConstraint(_in("tipo", EXERCISE_TIPOS), name="tipo_valido"),
        CheckConstraint(_in("origem", EXERCISE_ORIGENS), name="origem_valida"),
    )

    id: Mapped[str] = mapped_column(String(100), primary_key=True)  # ex.: lista1-2019-q4b
    concept_slug: Mapped[str] = mapped_column(ForeignKey("concepts.slug"), index=True)
    dificuldade: Mapped[int] = mapped_column(SmallInteger)
    tipo: Mapped[str] = mapped_column(String(12))
    enunciado_md: Mapped[str] = mapped_column(Text)
    enunciado: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    resposta: Mapped[dict[str, Any] | None] = mapped_column(JSONB)
    origem: Mapped[str] = mapped_column(String(10))
    fonte: Mapped[dict[str, Any] | None] = mapped_column(JSONB)  # {"arquivo", "questao"}
    seed_gerador: Mapped[int | None] = mapped_column(BigInteger)
    created_at: Mapped[datetime] = _now()
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class ExerciseConcept(Base):
    """Conceitos secundários de um exercício."""

    __tablename__ = "exercise_concepts"
    __table_args__ = (CheckConstraint("peso > 0 AND peso <= 1", name="peso_range"),)

    exercise_id: Mapped[str] = mapped_column(
        ForeignKey("exercises.id", ondelete="CASCADE"), primary_key=True
    )
    concept_slug: Mapped[str] = mapped_column(ForeignKey("concepts.slug"), primary_key=True)
    peso: Mapped[float] = mapped_column(Float)


class Attempt(Base):
    """Append-only: um trigger no banco recusa UPDATE e DELETE."""

    __tablename__ = "attempts"
    __table_args__ = (
        CheckConstraint("nota_parcial BETWEEN 0 AND 1", name="nota_parcial_range"),
        CheckConstraint("duracao_s >= 0", name="duracao_nao_negativa"),
        CheckConstraint("dicas_usadas >= 0", name="dicas_nao_negativas"),
        Index("ix_attempts_user_concept_created", "user_id", "concept_slug", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    exercise_id: Mapped[str] = mapped_column(ForeignKey("exercises.id"))
    concept_slug: Mapped[str] = mapped_column(ForeignKey("concepts.slug"))
    resposta: Mapped[dict[str, Any]] = mapped_column(JSONB)
    correto: Mapped[bool] = mapped_column(Boolean)
    nota_parcial: Mapped[float | None] = mapped_column(Float)
    error_step: Mapped[int | None] = mapped_column(Integer)
    error_concept: Mapped[str | None] = mapped_column(ForeignKey("concepts.slug"))
    duracao_s: Mapped[int | None] = mapped_column(Integer)
    dicas_usadas: Mapped[int] = mapped_column(Integer, server_default="0")
    autoavaliada: Mapped[bool] = mapped_column(Boolean, server_default="false")
    created_at: Mapped[datetime] = _now()


class Mastery(Base):
    """Derivado de ``attempts``; pode ser recalculado."""

    __tablename__ = "mastery"
    __table_args__ = (CheckConstraint(_in("level", MASTERY_LEVELS), name="level_valido"),)

    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"), primary_key=True)
    concept_slug: Mapped[str] = mapped_column(ForeignKey("concepts.slug"), primary_key=True)
    score: Mapped[float] = mapped_column(Float)
    evidence: Mapped[float] = mapped_column(Float)
    level: Mapped[str] = mapped_column(String(16))
    updated_at: Mapped[datetime] = _now()


class Recommendation(Base):
    """Log das recomendações, para avaliar o recomendador."""

    __tablename__ = "recommendations"
    __table_args__ = (
        CheckConstraint(_in("kind", RECOMMENDATION_KINDS), name="kind_valido"),
        CheckConstraint("dificuldade BETWEEN 1 AND 3", name="dificuldade_range"),
        Index("ix_recommendations_user_created", "user_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("users.id"))
    kind: Mapped[str] = mapped_column(String(16))
    concept_slug: Mapped[str] = mapped_column(ForeignKey("concepts.slug"))
    reason: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = _now()
    aceita: Mapped[bool | None] = mapped_column(Boolean)
    # Tentativa que gerou a recomendação (None quando veio de GET /me/recommendations).
    attempt_id: Mapped[int | None] = mapped_column(ForeignKey("attempts.id"))
    # Dificuldade sugerida (REVISAR: menor que a do exercício errado; DIAGNOSTICAR: 1).
    dificuldade: Mapped[int | None] = mapped_column(SmallInteger)


class LessonCompletion(Base):
    """Aulas que o usuário marcou como concluídas (estado atual; pode desmarcar).

    ``aula`` é o número da aula (frontmatter ``aula`` das notas, prefixo ``NN -`` do campo
    ``nota`` dos conceitos). Serve à recomendação e ao aproveitamento: "concluiu a aula 04
    mas erra posto" é um sinal diferente de "ainda não viu a aula 04".
    """

    __tablename__ = "lesson_completions"
    __table_args__ = (CheckConstraint("aula >= 1", name="aula_positiva"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    aula: Mapped[int] = mapped_column(SmallInteger, primary_key=True)
    created_at: Mapped[datetime] = _now()
