"""Modelos SQLAlchemy. Toda mudança aqui exige uma migração Alembic nova."""

from app.models.base import Base
from app.models.tables import (
    Attempt,
    Concept,
    ConceptEdge,
    Exercise,
    ExerciseConcept,
    LessonCompletion,
    Mastery,
    Recommendation,
    User,
)

__all__ = [
    "Attempt",
    "Base",
    "Concept",
    "ConceptEdge",
    "Exercise",
    "ExerciseConcept",
    "LessonCompletion",
    "Mastery",
    "Recommendation",
    "User",
]
