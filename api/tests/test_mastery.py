"""Domínio por conceito: fórmula da especificação, gravação a cada tentativa e /me/progress."""

import importlib.util
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from types import ModuleType

import pytest
from httpx import AsyncClient
from hypothesis import given
from hypothesis import strategies as st
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Mastery
from app.recommendation.mastery import NO_DATA, compute_mastery, rebuild_all

RegisterFn = Callable[..., Awaitable[dict[str, str]]]  # fixture `register` do conftest

ROOT = Path(__file__).resolve().parents[2]


def _reference() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "recomendacao_ref", ROOT / "docs" / "recomendacao_ref.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module  # o @dataclass do script procura o módulo aqui
    spec.loader.exec_module(module)
    return module


REF = _reference()


@given(st.lists(st.booleans(), max_size=40))
def test_igual_a_implementacao_de_referencia(results: list[bool]) -> None:
    ours, ref = compute_mastery(results), REF.mastery(results)
    assert ours.score == pytest.approx(ref.score)
    assert ours.evidence == pytest.approx(ref.evidence)
    assert ours.level == ref.level


def test_sem_tentativas() -> None:
    assert compute_mastery([]) == NO_DATA
    assert (NO_DATA.score, NO_DATA.evidence, NO_DATA.level) == (0.5, 0.0, "sem_dados")


def test_quatro_acertos_dominam_e_tres_nao_bastam() -> None:
    # 4 tentativas: evidência 1 + 0.85 + 0.85² + 0.85³ ≈ 3.19 ≥ 3 (seção 2 da especificação).
    four = compute_mastery([True] * 4)
    assert four.evidence == pytest.approx(3.186625)
    assert four.score == pytest.approx((3.186625 + 1) / (3.186625 + 2))  # ≈ 0.807
    assert four.level == "dominado"
    assert compute_mastery([True] * 3).level == "sem_dados"  # evidência 2.57
    assert compute_mastery([False] * 4).level == "fraco"


def test_tentativas_recentes_pesam_mais() -> None:
    errou_e_acertou = compute_mastery([False, False, True, True])
    acertou_e_errou = compute_mastery([True, True, False, False])
    assert errou_e_acertou.score > acertou_e_errou.score


# ---------- banco e API ----------

pytestmark_db = pytest.mark.usefixtures("seeded")


async def _attempt(client: AsyncClient, auth: dict[str, str], ex_id: str, rank: int) -> bool:
    r = await client.post(
        "/attempts", json={"exercise_id": ex_id, "resposta": {"rank": rank}}, headers=auth
    )
    assert r.status_code == 201, r.text
    return bool(r.json()["correto"])


async def _posto_exercise(
    client: AsyncClient, auth: dict[str, str], session: AsyncSession
) -> tuple[str, int]:
    from app.models import Exercise

    r = await client.post("/concepts/posto/exercises/gerar", params={"seed": 11}, headers=auth)
    ex = await session.get(Exercise, r.json()["id"])
    assert ex is not None and ex.resposta is not None
    return ex.id, int(ex.resposta["rank"])


@pytestmark_db
async def test_cada_tentativa_recalcula_o_dominio(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    ex_id, rank = await _posto_exercise(client, auth, session)
    results = [await _attempt(client, auth, ex_id, rank + d) for d in (1, 0, 0, 0, 0)]
    assert results == [False, True, True, True, True]

    m = await session.scalar(select(Mastery).where(Mastery.concept_slug == "posto"))
    assert m is not None
    expected = compute_mastery(results)
    assert m.score == pytest.approx(expected.score)
    assert m.evidence == pytest.approx(expected.evidence)
    # Acertos pesam 1 + .85 + .85² + .85³ ≈ 3.19; o erro antigo, .85⁴ ≈ 0.52:
    # score = (3.19 + 1) / (3.71 + 2) ≈ 0.733 → em_progresso.
    assert m.level == expected.level == "em_progresso"


@pytestmark_db
async def test_recalcular_do_zero_da_o_mesmo(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    ex_id, rank = await _posto_exercise(client, auth, session)
    for d in (0, 1, 0):
        await _attempt(client, auth, ex_id, rank + d)
    before = await session.scalar(select(Mastery))
    assert before is not None
    snapshot = (before.score, before.evidence, before.level)

    await session.execute(delete(Mastery))
    await session.commit()
    assert await rebuild_all(session) == 1
    session.expire_all()
    after = await session.scalar(select(Mastery))
    assert after is not None
    assert (after.score, after.evidence, after.level) == pytest.approx(snapshot)


@pytestmark_db
async def test_progress_exige_login(client: AsyncClient) -> None:
    assert (await client.get("/me/progress")).status_code == 401


@pytestmark_db
async def test_progress_so_mostra_as_proprias_tentativas(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    ana = await register("ana@example.com")
    bia = await register("bia@example.com")
    ex_id, rank = await _posto_exercise(client, ana, session)
    await _attempt(client, ana, ex_id, rank)
    await _attempt(client, ana, ex_id, rank + 1)

    def by_slug(body: list[dict[str, object]]) -> dict[str, dict[str, object]]:
        return {c["slug"]: c for c in body}  # type: ignore[misc]

    prog_ana = by_slug((await client.get("/me/progress", headers=ana)).json())
    assert (prog_ana["posto"]["tentativas"], prog_ana["posto"]["acertos"]) == (2, 1)
    assert prog_ana["posto"]["level"] == "sem_dados"  # evidência 1.85 < 3
    assert prog_ana["rref"]["tentativas"] == 0

    body_bia = (await client.get("/me/progress", headers=bia)).json()
    prog_bia = by_slug(body_bia)
    assert prog_bia["posto"]["tentativas"] == 0
    assert prog_bia["posto"]["score"] == 0.5
    # Todos os conceitos, na ordem do curso.
    assert [c["ordem"] for c in body_bia] == sorted(c["ordem"] for c in body_bia)
