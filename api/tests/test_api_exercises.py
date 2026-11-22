"""Rotas de exercícios: geração, filtro por origem e correção ponta a ponta."""

from collections.abc import Awaitable, Callable

import pytest
from httpx import AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attempt, Exercise

RegisterFn = Callable[..., Awaitable[dict[str, str]]]  # fixture `register` do conftest

pytestmark = pytest.mark.usefixtures("seeded")

GERAR = "/concepts/rref/exercises/gerar"


async def test_gerar_exige_login(client: AsyncClient) -> None:
    r = await client.post(GERAR)
    assert r.status_code == 401


async def test_gerar_grava_e_nao_expoe_gabarito(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    r = await client.post(GERAR, params={"dificuldade": 2, "seed": 42}, headers=auth)
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["id"] == "gen-rref-d2-42"
    assert (body["origem"], body["tipo"], body["dificuldade"]) == ("gerado", "computavel", 2)
    assert "resposta" not in body
    assert body["enunciado_md"].startswith("Encontre a forma escalonada reduzida")

    # Mesma semente: reaproveita, não duplica.
    r2 = await client.post(GERAR, params={"dificuldade": 2, "seed": 42}, headers=auth)
    assert r2.json() == body
    assert await session.scalar(select(func.count()).select_from(Exercise)) == 1
    ex = await session.get(Exercise, "gen-rref-d2-42")
    assert ex is not None and ex.seed_gerador == 42 and ex.resposta is not None


async def test_gerar_sem_semente_sorteia(client: AsyncClient, register: RegisterFn) -> None:
    auth = await register()
    ids = {(await client.post(GERAR, headers=auth)).json()["id"] for _ in range(3)}
    assert len(ids) == 3


async def test_conceito_sem_gerador_e_inexistente(
    client: AsyncClient, register: RegisterFn
) -> None:
    auth = await register()
    r = await client.post("/concepts/espacos-vetoriais/exercises/gerar", headers=auth)
    assert r.status_code == 422
    r = await client.post("/concepts/nao-existe/exercises/gerar", headers=auth)
    assert r.status_code == 404
    r = await client.post(GERAR, params={"dificuldade": 4}, headers=auth)
    assert r.status_code == 422


async def test_conceitos_dizem_se_tem_gerador(client: AsyncClient) -> None:
    concepts = {c["slug"]: c for c in (await client.get("/concepts")).json()}
    assert concepts["rref"]["gerador"] is True
    assert concepts["matriz-inversa"]["gerador"] is True
    assert concepts["espacos-vetoriais"]["gerador"] is False
    nodes = (await client.get("/concepts/graph")).json()["nodes"]
    assert any(n["slug"] == "posto" and n["gerador"] for n in nodes)


async def test_filtro_por_origem(client: AsyncClient, register: RegisterFn) -> None:
    auth = await register()
    await client.post(GERAR, params={"seed": 1}, headers=auth)
    url = "/concepts/rref/exercises"
    assert [e["id"] for e in (await client.get(url, params={"origem": "gerado"})).json()] == [
        "gen-rref-d1-1"
    ]
    assert (await client.get(url, params={"origem": "vault"})).json() == []
    assert len((await client.get(url)).json()) == 1
    assert (await client.get(url, params={"origem": "outra"})).status_code == 422


async def test_tentativa_em_exercicio_gerado_ponta_a_ponta(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    ex_id = (await client.post(GERAR, params={"seed": 7}, headers=auth)).json()["id"]
    ex = await session.get(Exercise, ex_id)
    assert ex is not None and ex.resposta is not None

    certo = {"exercise_id": ex_id, "resposta": {"matrix": ex.resposta["matrix"]}}
    r = await client.post("/attempts", json=certo, headers=auth)
    assert r.status_code == 201, r.text
    assert r.json()["correto"] is True

    rows = ex.enunciado["matrix"]["rows"]  # type: ignore[index]
    errado = {"exercise_id": ex_id, "resposta": {"matrix": {"rows": rows, "aug": 0}}}
    r = await client.post("/attempts", json=errado, headers=auth)
    assert r.json()["correto"] is False


async def test_tentativa_grava_o_conceito_do_erro(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    r = await client.post("/concepts/posto/exercises/gerar", params={"seed": 3}, headers=auth)
    ex_id = r.json()["id"]
    ex = await session.get(Exercise, ex_id)
    assert ex is not None and ex.resposta is not None
    errado = ex.resposta["rank"] + 1
    r = await client.post(
        "/attempts", json={"exercise_id": ex_id, "resposta": {"rank": errado}}, headers=auth
    )
    assert r.status_code == 201
    assert (r.json()["correto"], r.json()["error_concept"]) == (False, "posto")
    attempt = await session.scalar(select(Attempt).where(Attempt.exercise_id == ex_id))
    assert attempt is not None and attempt.error_concept == "posto"
