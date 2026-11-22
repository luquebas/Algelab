"""Fixtures da API. Os testes de banco usam um Postgres real (``TEST_DATABASE_URL``).

Sem banco disponível, eles são pulados com o motivo (``-ra`` mostra no resumo).
"""

import asyncio
import os
from collections.abc import AsyncIterator, Awaitable, Callable
from pathlib import Path

import pytest
from dotenv import dotenv_values

API_DIR = Path(__file__).resolve().parents[1]
ROOT = API_DIR.parent
CONCEPTS_YAML = ROOT / "content" / "concepts.yaml"

_dotenv = {k.lstrip("﻿"): v for k, v in dotenv_values(ROOT / ".env").items() if v}
TEST_DATABASE_URL = (
    os.environ.get("TEST_DATABASE_URL")
    or _dotenv.get("TEST_DATABASE_URL")
    or "postgresql+asyncpg://algelab:algelab@localhost:5432/algelab_test"
)
# Antes de importar o app: a API e o Alembic usam o banco de teste, nunca o de dev.
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("JWT_SECRET", "segredo-de-teste-com-mais-de-32-caracteres!")

from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from httpx import ASGITransport, AsyncClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine  # noqa: E402
from sqlalchemy.pool import NullPool  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import get_session  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402
from app.seed import seed_concepts  # noqa: E402
from app.services.concept_graph import load_concepts  # noqa: E402

get_settings.cache_clear()

TABLES = ", ".join(t.name for t in Base.metadata.sorted_tables)


def alembic_config(url: str) -> Config:
    cfg = Config(str(API_DIR / "alembic.ini"))
    cfg.attributes["database_url"] = url
    return cfg


async def _probe(url: str) -> None:
    engine = create_async_engine(url, poolclass=NullPool)
    try:
        async with engine.connect():
            pass
    finally:
        await engine.dispose()


@pytest.fixture(scope="session")
def database_url() -> str:
    """Banco de teste migrado do zero (downgrade base → upgrade head)."""
    try:
        asyncio.run(_probe(TEST_DATABASE_URL))
    except Exception as exc:
        pytest.skip(
            f"Postgres de teste indisponível ({type(exc).__name__}): rode `docker compose up -d db`"
        )
    cfg = alembic_config(TEST_DATABASE_URL)
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    return TEST_DATABASE_URL


@pytest.fixture
async def session_factory(database_url: str) -> AsyncIterator[async_sessionmaker[AsyncSession]]:
    engine = create_async_engine(database_url, poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.execute(text(f"TRUNCATE {TABLES} RESTART IDENTITY CASCADE"))
    yield async_sessionmaker(engine, expire_on_commit=False)
    await engine.dispose()


@pytest.fixture
async def session(
    session_factory: async_sessionmaker[AsyncSession],
) -> AsyncIterator[AsyncSession]:
    async with session_factory() as s:
        yield s


@pytest.fixture
async def client(session_factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[AsyncClient]:
    async def override() -> AsyncIterator[AsyncSession]:
        async with session_factory() as s:
            yield s

    app.dependency_overrides[get_session] = override
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c
    app.dependency_overrides.clear()


@pytest.fixture
async def lab_client() -> AsyncIterator[AsyncClient]:
    """Cliente sem banco, para rotas que não o usam (laboratório, health)."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture
async def seeded(session: AsyncSession) -> None:
    await seed_concepts(session, load_concepts(CONCEPTS_YAML))


RegisterFn = Callable[..., Awaitable[dict[str, str]]]


@pytest.fixture
def register(client: AsyncClient) -> RegisterFn:
    """Cadastra e faz login; devolve os headers de autorização."""

    async def _register(
        email: str = "aluna@example.com", senha: str = "senha-forte-1"
    ) -> dict[str, str]:
        r = await client.post(
            "/auth/register", json={"email": email, "nome": "Aluna", "senha": senha}
        )
        assert r.status_code == 201, r.text
        r = await client.post("/auth/login", data={"username": email, "password": senha})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _register
