"""Esquema inicial: usuários, grafo, exercícios, tentativas, domínio e recomendações.

Revision ID: 0001
Revises:
Create Date: 2026-11-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")


def _fk(table: str, column: str, ref: str, ondelete: str | None = None) -> sa.ForeignKeyConstraint:
    ref_table, _ = ref.split(".")
    return sa.ForeignKeyConstraint(
        [column], [ref], name=f"fk_{table}_{column}_{ref_table}", ondelete=ondelete
    )


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("nome", sa.String(120), nullable=False),
        sa.Column("password_hash", sa.String(255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("email", name="uq_users_email"),
    )

    op.create_table(
        "concepts",
        sa.Column("slug", sa.String(64), nullable=False),
        sa.Column("titulo", sa.String(200), nullable=False),
        sa.Column("bloco", sa.SmallInteger(), nullable=False),
        sa.Column("ordem", sa.Integer(), nullable=False),
        sa.Column("nota", sa.String(300), nullable=False),
        sa.Column("algoritmo", sa.String(64), nullable=True),
        sa.PrimaryKeyConstraint("slug", name="pk_concepts"),
        sa.UniqueConstraint("ordem", name="uq_concepts_ordem"),
        sa.UniqueConstraint("algoritmo", name="uq_concepts_algoritmo"),
    )

    op.create_table(
        "concept_edges",
        sa.Column("prereq_slug", sa.String(64), nullable=False),
        sa.Column("concept_slug", sa.String(64), nullable=False),
        sa.Column("peso", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("prereq_slug", "concept_slug", name="pk_concept_edges"),
        _fk("concept_edges", "prereq_slug", "concepts.slug", "CASCADE"),
        _fk("concept_edges", "concept_slug", "concepts.slug", "CASCADE"),
        sa.CheckConstraint("peso > 0 AND peso <= 1", name="peso_range"),
        sa.CheckConstraint("prereq_slug <> concept_slug", name="no_self_loop"),
    )

    op.create_table(
        "exercises",
        sa.Column("id", sa.String(100), nullable=False),
        sa.Column("concept_slug", sa.String(64), nullable=False),
        sa.Column("dificuldade", sa.SmallInteger(), nullable=False),
        sa.Column("tipo", sa.String(12), nullable=False),
        sa.Column("enunciado_md", sa.Text(), nullable=False),
        sa.Column("enunciado", postgresql.JSONB(), nullable=True),
        sa.Column("resposta", postgresql.JSONB(), nullable=True),
        sa.Column("origem", sa.String(10), nullable=False),
        sa.Column("fonte", postgresql.JSONB(), nullable=True),
        sa.Column("seed_gerador", sa.BigInteger(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_exercises"),
        _fk("exercises", "concept_slug", "concepts.slug"),
        sa.CheckConstraint("dificuldade BETWEEN 1 AND 3", name="dificuldade_range"),
        sa.CheckConstraint("tipo IN ('computavel', 'aberta')", name="tipo_valido"),
        sa.CheckConstraint("origem IN ('vault', 'gerado')", name="origem_valida"),
    )
    op.create_index("ix_exercises_concept_slug", "exercises", ["concept_slug"])

    op.create_table(
        "exercise_concepts",
        sa.Column("exercise_id", sa.String(100), nullable=False),
        sa.Column("concept_slug", sa.String(64), nullable=False),
        sa.Column("peso", sa.Float(), nullable=False),
        sa.PrimaryKeyConstraint("exercise_id", "concept_slug", name="pk_exercise_concepts"),
        _fk("exercise_concepts", "exercise_id", "exercises.id", "CASCADE"),
        _fk("exercise_concepts", "concept_slug", "concepts.slug"),
        sa.CheckConstraint("peso > 0 AND peso <= 1", name="peso_range"),
    )

    op.create_table(
        "attempts",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("exercise_id", sa.String(100), nullable=False),
        sa.Column("concept_slug", sa.String(64), nullable=False),
        sa.Column("resposta", postgresql.JSONB(), nullable=False),
        sa.Column("correto", sa.Boolean(), nullable=False),
        sa.Column("nota_parcial", sa.Float(), nullable=True),
        sa.Column("error_step", sa.Integer(), nullable=True),
        sa.Column("error_concept", sa.String(64), nullable=True),
        sa.Column("duracao_s", sa.Integer(), nullable=True),
        sa.Column("dicas_usadas", sa.Integer(), server_default="0", nullable=False),
        sa.Column("autoavaliada", sa.Boolean(), server_default="false", nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_attempts"),
        _fk("attempts", "user_id", "users.id"),
        _fk("attempts", "exercise_id", "exercises.id"),
        _fk("attempts", "concept_slug", "concepts.slug"),
        _fk("attempts", "error_concept", "concepts.slug"),
        sa.CheckConstraint("nota_parcial BETWEEN 0 AND 1", name="nota_parcial_range"),
        sa.CheckConstraint("duracao_s >= 0", name="duracao_nao_negativa"),
        sa.CheckConstraint("dicas_usadas >= 0", name="dicas_nao_negativas"),
    )
    op.create_index(
        "ix_attempts_user_concept_created", "attempts", ["user_id", "concept_slug", "created_at"]
    )
    # attempts é append-only: o próprio banco recusa UPDATE e DELETE.
    op.execute(
        """
        CREATE FUNCTION attempts_append_only() RETURNS trigger AS $$
        BEGIN
            RAISE EXCEPTION 'attempts é append-only: % não é permitido', TG_OP;
        END;
        $$ LANGUAGE plpgsql
        """
    )
    op.execute(
        """
        CREATE TRIGGER attempts_append_only
        BEFORE UPDATE OR DELETE ON attempts
        FOR EACH ROW EXECUTE FUNCTION attempts_append_only()
        """
    )

    op.create_table(
        "mastery",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("concept_slug", sa.String(64), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("evidence", sa.Float(), nullable=False),
        sa.Column("level", sa.String(16), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        # A PK (user_id, concept_slug) já serve de índice para mastery(user_id).
        sa.PrimaryKeyConstraint("user_id", "concept_slug", name="pk_mastery"),
        _fk("mastery", "user_id", "users.id"),
        _fk("mastery", "concept_slug", "concepts.slug"),
        sa.CheckConstraint(
            "level IN ('sem_dados', 'fraco', 'em_progresso', 'dominado')",
            name="level_valido",
        ),
    )

    op.create_table(
        "recommendations",
        sa.Column("id", sa.BigInteger(), sa.Identity(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(16), nullable=False),
        sa.Column("concept_slug", sa.String(64), nullable=False),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("aceita", sa.Boolean(), nullable=True),
        sa.PrimaryKeyConstraint("id", name="pk_recommendations"),
        _fk("recommendations", "user_id", "users.id"),
        _fk("recommendations", "concept_slug", "concepts.slug"),
        sa.CheckConstraint(
            "kind IN ('voltar', 'diagnosticar', 'revisar', 'avancar')",
            name="kind_valido",
        ),
    )
    op.create_index("ix_recommendations_user_id", "recommendations", ["user_id"])


def downgrade() -> None:
    op.drop_table("recommendations")
    op.drop_table("mastery")
    op.execute("DROP TRIGGER attempts_append_only ON attempts")
    op.execute("DROP FUNCTION attempts_append_only()")
    op.drop_table("attempts")
    op.drop_table("exercise_concepts")
    op.drop_table("exercises")
    op.drop_table("concept_edges")
    op.drop_table("concepts")
    op.drop_table("users")
