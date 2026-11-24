"""Recomendação v1: cenários A–D, igualdade com a referência, log e rotas."""

import importlib.util
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path
from types import ModuleType

import pytest
from httpx import AsyncClient
from hypothesis import given, settings
from hypothesis import strategies as st
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Exercise, Mastery, Recommendation
from app.recommendation import params
from app.recommendation.engine import (
    ConceptGraph,
    ConceptNode,
    ancestors,
    frontier,
    recommend,
)
from app.recommendation.mastery import MasteryValue, compute_mastery
from app.services.concept_graph import load_concepts

RegisterFn = Callable[..., Awaitable[dict[str, str]]]

ROOT = Path(__file__).resolve().parents[2]
CONCEPTS = ROOT / "content" / "concepts.yaml"


def _reference() -> ModuleType:
    spec = importlib.util.spec_from_file_location(
        "recomendacao_ref", ROOT / "docs" / "recomendacao_ref.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


REF = _reference()
REF_CONCEPTS, REF_PREREQS, REF_ORDER = REF.load_graph(str(CONCEPTS))

SPECS = load_concepts(CONCEPTS)
GRAPH = ConceptGraph(
    {c.slug: ConceptNode(c.titulo, c.ordem) for c in SPECS},
    {c.slug: {p.slug: p.peso for p in c.prereqs} for c in SPECS},
)
SLUGS = [c.slug for c in SPECS]

T, F = True, False
OK = [T] * 8
BASE = {
    s: OK
    for s in [
        "equacao-linear",
        "sistemas-lineares",
        "operacoes-elementares",
        "escalonamento",
        "matrizes",
        "gauss",
        "rref",
        "solucao-parametrica",
        "posto",
        "teorema-do-posto",
        "sistemas-homogeneos",
        "espacos-vetoriais",
        "subespacos",
        "combinacao-linear",
        "conjunto-gerado",
        "conjunto-gerador",
    ]
}
# Os mesmos históricos de docs/recomendacao_ref.py.
SCENARIOS = {
    "A": (
        "base-e-dimensao",
        False,
        {
            **BASE,
            "dependencia-linear": [T, F, T, F, F, T, F, F, T, F],
            "base-e-dimensao": [F, F],
        },
        ("voltar", "dependencia-linear"),
    ),
    "B": (
        "nucleo-e-imagem",
        False,
        {
            **BASE,
            "posto": [T, F, F, T, F],
            "teorema-do-posto": [F, T, F, F],
            "sistemas-homogeneos": [F, F, T],
            "dependencia-linear": [F, T, F, F],
            "base-e-dimensao": [T, F, F],
            "transformacoes-lineares": OK,
        },
        ("voltar", "posto"),
    ),
    "C": (
        "base-e-dimensao",
        False,
        {**BASE, "dependencia-linear": OK, "base-e-dimensao": [T, F, T, F]},
        ("revisar", "base-e-dimensao"),
    ),
    "D": ("conjunto-gerado", True, BASE, ("avancar", "aplicacoes")),
}


def _mastery(history: dict[str, list[bool]]) -> dict[str, MasteryValue]:
    return {s: compute_mastery(r) for s, r in history.items()}


@pytest.mark.parametrize("name", sorted(SCENARIOS))
def test_cenarios_da_especificacao(name: str) -> None:
    target, correct, history, expected = SCENARIOS[name]
    s = recommend(GRAPH, target, correct, _mastery(history))
    assert (s.kind, s.concept) == expected
    ref = REF.recommend(target, correct, history, REF_CONCEPTS, REF_PREREQS, REF_ORDER)
    assert (s.kind, s.concept) == ref[:2]


def test_motivo_traz_o_numero() -> None:
    target, correct, history, _ = SCENARIOS["A"]
    s = recommend(GRAPH, target, correct, _mastery(history))
    assert "40%" in s.reason and "Dependência e independência linear" in s.reason
    target, correct, history, _ = SCENARIOS["C"]
    c = recommend(GRAPH, target, correct, _mastery(history), dificuldade=3)
    assert "%" in c.reason
    assert c.dificuldade == 2  # REVISAR: uma dificuldade abaixo da do exercício errado


def test_diagnosticar_pede_quatro_exercicios_faceis() -> None:
    # Errou dependência linear sem nenhum dado sobre os pré-requisitos.
    s = recommend(GRAPH, "dependencia-linear", False, {})
    assert s.kind == "diagnosticar"
    assert (s.dificuldade, s.quantidade) == (1, params.DIAGNOSTICO_N)
    assert s.concept in ancestors(GRAPH, "dependencia-linear")
    ref = REF.recommend("dependencia-linear", False, {}, REF_CONCEPTS, REF_PREREQS, REF_ORDER)
    assert (s.kind, s.concept) == ref[:2]


def test_revisar_nao_sugere_dificuldade_abaixo_de_um() -> None:
    target, correct, history, _ = SCENARIOS["C"]
    assert recommend(GRAPH, target, correct, _mastery(history), dificuldade=1).dificuldade == 1


def test_sem_tentativas_comeca_pelo_inicio_do_curso() -> None:
    s = recommend(GRAPH, None, True, {})
    assert (s.kind, s.concept) == ("avancar", "equacao-linear")
    assert frontier(GRAPH, {}) == "equacao-linear"


def test_tudo_dominado_vira_revisao() -> None:
    everything = {s: compute_mastery(OK) for s in SLUGS}
    s = recommend(GRAPH, "posto", True, everything)
    assert (s.kind, s.concept) == ("revisar", "posto")


def test_ancestrais_respeitam_a_profundidade() -> None:
    anc = ancestors(GRAPH, "tl-determinada-por-base")
    assert anc and max(d for d, _ in anc.values()) <= params.MAX_DEPTH
    assert anc == REF.ancestors("tl-determinada-por-base", REF_PREREQS)


histories = st.dictionaries(
    st.sampled_from(SLUGS), st.lists(st.booleans(), min_size=0, max_size=12), max_size=len(SLUGS)
)


@settings(max_examples=300, deadline=None)
@given(histories, st.sampled_from(SLUGS), st.booleans())
def test_igual_a_referencia_em_historicos_aleatorios(
    history: dict[str, list[bool]], target: str, correct: bool
) -> None:
    ours = recommend(GRAPH, target, correct, _mastery(history))
    ref = REF.recommend(target, correct, history, REF_CONCEPTS, REF_PREREQS, REF_ORDER)
    assert (ours.kind, ours.concept) == ref[:2]


def test_autoavaliada_pesa_menos() -> None:
    corrigida = compute_mastery([T, T, T, T])
    aberta = compute_mastery([T, T, T, T], [params.AUTOAVALIADA_PESO] * 4)
    assert aberta.evidence == pytest.approx(corrigida.evidence * params.AUTOAVALIADA_PESO)
    assert aberta.level == "sem_dados" and corrigida.level == "dominado"
    assert compute_mastery([T, F], [1.0, 1.0]) == compute_mastery([T, F])


# ---------- banco e API ----------

pytestmark_db = pytest.mark.usefixtures("seeded")


async def _posto_exercise(client: AsyncClient, auth: dict[str, str]) -> tuple[str, int]:
    r = await client.post(
        "/concepts/posto/exercises/gerar", params={"seed": 11, "dificuldade": 2}, headers=auth
    )
    assert r.status_code in (200, 201), r.text
    return r.json()["id"], r.json()["dificuldade"]


async def _rank(session: AsyncSession, ex_id: str) -> int:
    ex = await session.get(Exercise, ex_id)
    assert ex is not None and ex.resposta is not None
    return int(ex.resposta["rank"])


@pytestmark_db
async def test_tentativa_devolve_e_grava_a_recomendacao(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    ex_id, dificuldade = await _posto_exercise(client, auth)
    rank = await _rank(session, ex_id)

    r = await client.post(
        "/attempts", json={"exercise_id": ex_id, "resposta": {"rank": rank + 1}}, headers=auth
    )
    assert r.status_code == 201, r.text
    body = r.json()
    rec = body["recomendacao"]
    # Errou posto sem dados nos pré-requisitos: diagnosticar a raiz (gauss → … → início).
    expected = recommend(GRAPH, "posto", False, {"posto": compute_mastery([False])}, dificuldade)
    assert (rec["kind"], rec["concept_slug"]) == (expected.kind, expected.concept)
    assert rec["reason"] == expected.reason
    assert rec["titulo"] and rec["aceita"] is None

    row = await session.get(Recommendation, rec["id"])
    assert row is not None
    assert row.attempt_id == body["id"]
    assert (row.kind, row.concept_slug, row.dificuldade) == (
        rec["kind"],
        rec["concept_slug"],
        rec["dificuldade"],
    )


@pytestmark_db
async def test_get_recomendacoes_nao_duplica_o_log(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    r1 = await client.get("/me/recommendations", headers=auth)
    assert r1.status_code == 200, r1.text
    assert (r1.json()["atual"]["kind"], r1.json()["atual"]["concept_slug"]) == (
        "avancar",
        "equacao-linear",
    )
    r2 = await client.get("/me/recommendations", headers=auth)
    assert r2.json()["atual"]["id"] == r1.json()["atual"]["id"]
    assert await session.scalar(select(func.count()).select_from(Recommendation)) == 1

    ex_id, _ = await _posto_exercise(client, auth)
    rank = await _rank(session, ex_id)
    post = await client.post(
        "/attempts", json={"exercise_id": ex_id, "resposta": {"rank": rank + 1}}, headers=auth
    )
    r3 = await client.get("/me/recommendations", headers=auth)
    data = r3.json()
    assert data["atual"]["id"] == post.json()["recomendacao"]["id"]  # a mesma, sem linha nova
    assert [h["id"] for h in data["historico"]] == [data["atual"]["id"], r1.json()["atual"]["id"]]


@pytestmark_db
async def test_aceitar_so_a_propria_recomendacao(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    ana = await register("ana@example.com")
    bia = await register("bia@example.com")
    rec_id = (await client.get("/me/recommendations", headers=ana)).json()["atual"]["id"]

    assert (
        await client.put(f"/me/recommendations/{rec_id}", json={"aceita": True}, headers=bia)
    ).status_code == 404
    assert (
        await client.put("/me/recommendations/999999", json={"aceita": True}, headers=ana)
    ).status_code == 404
    r = await client.put(f"/me/recommendations/{rec_id}", json={"aceita": True}, headers=ana)
    assert r.status_code == 200 and r.json()["aceita"] is True
    row = await session.get(Recommendation, rec_id)
    assert row is not None and row.aceita is True

    other = (await client.get("/me/recommendations", headers=bia)).json()
    assert [h["id"] for h in other["historico"]] == [other["atual"]["id"]]  # não vê as da Ana


@pytestmark_db
async def test_recomendacoes_exigem_login(client: AsyncClient) -> None:
    assert (await client.get("/me/recommendations")).status_code == 401
    assert (await client.put("/me/recommendations/1", json={"aceita": True})).status_code == 401


@pytestmark_db
async def test_questao_aberta_pesa_menos_no_dominio(
    client: AsyncClient, register: RegisterFn, session: AsyncSession
) -> None:
    auth = await register()
    session.add(
        Exercise(
            id="lista-teste-q1",
            concept_slug="subespacos",
            dificuldade=2,
            tipo="aberta",
            enunciado_md="Prove que…",
            origem="vault",
        )
    )
    await session.commit()
    for _ in range(4):
        r = await client.post(
            "/attempts",
            json={"exercise_id": "lista-teste-q1", "resposta": {"self_assessment": True}},
            headers=auth,
        )
        assert r.status_code == 201, r.text
    m = await session.scalar(select(Mastery).where(Mastery.concept_slug == "subespacos"))
    assert m is not None
    expected = compute_mastery([T] * 4, [params.AUTOAVALIADA_PESO] * 4)
    assert m.evidence == pytest.approx(expected.evidence)
    assert m.level == "sem_dados"  # 4 acertos corrigidos dominariam; autoavaliados, não


def test_rebuild_mastery_cli(database_url: str, capsys: pytest.CaptureFixture[str]) -> None:
    from app.rebuild_mastery import main

    assert main(["rebuild_mastery", "extra"]) == 2
    assert main(["rebuild_mastery"]) == 0
    assert "Domínio recalculado" in capsys.readouterr().out
