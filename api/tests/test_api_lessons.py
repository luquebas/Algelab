"""Aulas concluídas (/me/aulas): marcar, desmarcar, listar e isolamento entre usuários."""

from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import LessonCompletion
from app.routers.lessons import lesson_prefix

pytestmark = pytest.mark.usefixtures("seeded")

RegisterFn = Callable[..., Awaitable[dict[str, str]]]  # fixture `register` do conftest


def test_lesson_prefix() -> None:
    assert lesson_prefix(4) == "%/04 - %"
    assert lesson_prefix(12) == "%/12 - %"


async def test_exige_login(client: AsyncClient) -> None:
    assert (await client.get("/me/aulas")).status_code == 401
    assert (await client.put("/me/aulas/1")).status_code == 401
    assert (await client.delete("/me/aulas/1")).status_code == 401


async def test_marcar_listar_e_conceitos_da_aula(client: AsyncClient, register: RegisterFn) -> None:
    auth = await register()
    assert (await client.get("/me/aulas", headers=auth)).json() == []

    r = await client.put("/me/aulas/4", headers=auth)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["aula"] == 4
    # Conceitos da aula 04 em content/concepts.yaml, na ordem do curso.
    assert body["conceitos"] == ["posto", "teorema-do-posto", "sistemas-homogeneos"]

    await client.put("/me/aulas/1", headers=auth)
    aulas = [a["aula"] for a in (await client.get("/me/aulas", headers=auth)).json()]
    assert aulas == [1, 4]


async def test_marcar_de_novo_e_idempotente_e_mantem_a_data(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    first = (await client.put("/me/aulas/2", headers=auth)).json()
    again = (await client.put("/me/aulas/2", headers=auth)).json()
    assert again["concluida_em"] == first["concluida_em"]
    assert await session.scalar(select(func.count()).select_from(LessonCompletion)) == 1


async def test_desmarcar(client: AsyncClient, register: RegisterFn) -> None:
    auth = await register()
    await client.put("/me/aulas/3", headers=auth)
    assert (await client.delete("/me/aulas/3", headers=auth)).status_code == 204
    assert (await client.get("/me/aulas", headers=auth)).json() == []
    # Desmarcar o que não está marcado não é erro.
    assert (await client.delete("/me/aulas/3", headers=auth)).status_code == 204


@pytest.mark.parametrize(("aula", "status"), [(99, 404), (0, 422), (100, 422), ("x", 422)])
async def test_aula_invalida(
    client: AsyncClient, register: RegisterFn, aula: object, status: int
) -> None:
    auth = await register()
    assert (await client.put(f"/me/aulas/{aula}", headers=auth)).status_code == status


async def test_cada_usuario_ve_so_as_proprias(client: AsyncClient, register: RegisterFn) -> None:
    ana = await register("ana@example.com")
    bia = await register("bia@example.com")
    await client.put("/me/aulas/1", headers=ana)
    await client.put("/me/aulas/5", headers=bia)
    assert [a["aula"] for a in (await client.get("/me/aulas", headers=ana)).json()] == [1]
    # Bia desmarcar a aula 1 não mexe na marcação da Ana.
    await client.delete("/me/aulas/1", headers=bia)
    assert [a["aula"] for a in (await client.get("/me/aulas", headers=ana)).json()] == [1]


async def test_cors_libera_put_e_delete(client: AsyncClient) -> None:
    r = await client.options(
        "/me/aulas/1",
        headers={"Origin": "http://localhost:4321", "Access-Control-Request-Method": "PUT"},
    )
    assert r.status_code == 200
    assert "PUT" in r.headers["access-control-allow-methods"]
