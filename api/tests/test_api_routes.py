"""Rotas com banco: autenticação, conceitos e tentativas."""

from collections.abc import Awaitable, Callable
from typing import Any

import pytest
from httpx import AsyncClient
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Attempt, Exercise, User

RegisterFn = Callable[..., Awaitable[dict[str, str]]]  # fixture `register` do conftest

# ---------- autenticação ----------


async def test_register_login_me(client: AsyncClient, register: RegisterFn) -> None:
    headers = await register("Aluna@Example.com")
    r = await client.get("/me", headers=headers)
    assert r.status_code == 200
    body = r.json()
    assert body["email"] == "aluna@example.com"
    assert body["nome"] == "Aluna"
    assert "password_hash" not in body and "senha" not in body


async def test_password_is_hashed(client: AsyncClient, session: AsyncSession) -> None:
    await client.post(
        "/auth/register", json={"email": "b@example.com", "nome": "B", "senha": "senha-forte-1"}
    )
    user = await session.scalar(select(User))
    assert user is not None
    assert user.password_hash.startswith("$argon2id$")


async def test_duplicate_email_case_insensitive(client: AsyncClient, register: RegisterFn) -> None:
    await register("c@example.com")
    r = await client.post(
        "/auth/register", json={"email": "C@EXAMPLE.COM", "nome": "C", "senha": "senha-forte-1"}
    )
    assert r.status_code == 409


@pytest.mark.parametrize(
    "payload",
    [
        {"email": "nao-e-email", "nome": "X", "senha": "senha-forte-1"},
        {"email": "x@example.com", "nome": "X", "senha": "curta"},
        {"email": "x@example.com", "nome": "", "senha": "senha-forte-1"},
    ],
)
async def test_register_validation(client: AsyncClient, payload: dict[str, str]) -> None:
    assert (await client.post("/auth/register", json=payload)).status_code == 422


@pytest.mark.parametrize(
    ("username", "password"),
    [("d@example.com", "senha-errada"), ("ninguem@example.com", "senha-forte-1")],
)
async def test_login_fails(
    client: AsyncClient, register: RegisterFn, username: str, password: str
) -> None:
    await register("d@example.com")
    r = await client.post("/auth/login", data={"username": username, "password": password})
    assert r.status_code == 401
    assert r.json()["detail"] == "E-mail ou senha incorretos"


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer lixo"}])
async def test_me_requires_valid_token(client: AsyncClient, headers: dict[str, str]) -> None:
    assert (await client.get("/me", headers=headers)).status_code == 401


# ---------- conceitos e exercícios ----------


def _exercise(id: str, concept: str, dificuldade: int = 1, **extra: Any) -> Exercise:
    data: dict[str, Any] = {
        "tipo": "computavel",
        "enunciado_md": "Calcule a forma escalonada reduzida.",
        "enunciado": {"op": "rref", "matrix": {"rows": [[2, 1, -2, 10], [3, 2, 2, 1]], "aug": 1}},
        "resposta": {"matrix": {"rows": [["1", "0", "-6", "19"], ["0", "1", "10", "-28"]]}},
        "origem": "gerado",
        **extra,
    }
    return Exercise(id=id, concept_slug=concept, dificuldade=dificuldade, **data)


async def test_concepts_and_graph(client: AsyncClient, seeded: None) -> None:
    concepts = (await client.get("/concepts")).json()
    ordens = [c["ordem"] for c in concepts]
    assert ordens == sorted(ordens)
    assert concepts[0]["slug"] == "equacao-linear"

    graph = (await client.get("/concepts/graph")).json()
    assert graph["order"] == [c["slug"] for c in concepts]
    position = {s: i for i, s in enumerate(graph["order"])}
    assert graph["edges"]
    for e in graph["edges"]:
        assert position[e["prereq_slug"]] < position[e["concept_slug"]]
    assert {"prereq_slug": "gauss", "concept_slug": "rref", "peso": 1.0} in graph["edges"]


async def test_concept_exercises(client: AsyncClient, session: AsyncSession, seeded: None) -> None:
    session.add_all(
        [_exercise("e1", "rref", 1), _exercise("e2", "rref", 2), _exercise("e3", "posto")]
    )
    await session.commit()

    r = await client.get("/concepts/rref/exercises")
    assert [e["id"] for e in r.json()] == ["e1", "e2"]
    assert all("resposta" not in e for e in r.json())
    r = await client.get("/concepts/rref/exercises", params={"dificuldade": 2})
    assert [e["id"] for e in r.json()] == ["e2"]
    assert (
        await client.get("/concepts/rref/exercises", params={"dificuldade": 4})
    ).status_code == 422
    assert (await client.get("/concepts/nao-existe/exercises")).status_code == 404


# ---------- tentativas ----------


@pytest.fixture
async def exercises(session: AsyncSession, seeded: None) -> None:
    session.add_all(
        [
            _exercise("rref-1", "rref"),
            _exercise(
                "aberta-1",
                "teorema-do-posto",
                tipo="aberta",
                enunciado=None,
                resposta=None,
                enunciado_md="Prove o Teorema do Posto.",
            ),
            _exercise("quebrado-1", "rref", enunciado=None),
        ]
    )
    await session.commit()


RIGHT = {"matrix": {"rows": [[1, 0, -6, 19], [0, 1, 10, -28]], "aug": 1}}
WRONG = {"matrix": {"rows": [[1, 0, -6, -19], [0, 1, 10, -28]], "aug": 1}}


async def test_attempt_requires_auth(client: AsyncClient, exercises: None) -> None:
    r = await client.post("/attempts", json={"exercise_id": "rref-1", "resposta": RIGHT})
    assert r.status_code == 401


async def test_attempts_are_graded_and_recorded(
    client: AsyncClient, session: AsyncSession, register: RegisterFn, exercises: None
) -> None:
    headers = await register()
    r = await client.post(
        "/attempts",
        headers=headers,
        json={"exercise_id": "rref-1", "resposta": RIGHT, "duracao_s": 95, "dicas_usadas": 1},
    )
    assert r.status_code == 201, r.text
    body = r.json()
    assert body["correto"] is True
    assert body["nota_parcial"] == 1.0
    assert body["concept_slug"] == "rref"
    # Acertou sem histórico nos pré-requisitos: avança para o início do curso (fase 5).
    assert (body["recomendacao"]["kind"], body["recomendacao"]["concept_slug"]) == (
        "avancar",
        "equacao-linear",
    )

    r = await client.post(
        "/attempts", headers=headers, json={"exercise_id": "rref-1", "resposta": WRONG}
    )
    assert r.json()["correto"] is False
    assert "equivalente" in r.json()["feedback"]

    rows = list(await session.scalars(select(Attempt).order_by(Attempt.id)))
    assert [a.correto for a in rows] == [True, False]
    assert rows[0].duracao_s == 95 and rows[0].dicas_usadas == 1
    assert rows[1].resposta == WRONG
    assert rows[0].autoavaliada is False


async def test_client_cannot_decide_correctness(
    client: AsyncClient, session: AsyncSession, register: RegisterFn, exercises: None
) -> None:
    headers = await register()
    r = await client.post(
        "/attempts",
        headers=headers,
        json={"exercise_id": "rref-1", "resposta": {**WRONG, "correto": True}},
    )
    assert r.json()["correto"] is False


async def test_open_question_is_self_assessed(
    client: AsyncClient, session: AsyncSession, register: RegisterFn, exercises: None
) -> None:
    headers = await register()
    r = await client.post(
        "/attempts",
        headers=headers,
        json={"exercise_id": "aberta-1", "resposta": {"self_assessment": True}},
    )
    assert r.status_code == 201
    assert r.json()["correto"] is True
    assert r.json()["autoavaliada"] is True
    attempt = await session.scalar(select(Attempt))
    assert attempt is not None and attempt.autoavaliada is True


@pytest.mark.parametrize(
    ("payload", "status"),
    [
        ({"exercise_id": "nao-existe", "resposta": RIGHT}, 404),
        ({"exercise_id": "rref-1", "resposta": {"matrix": {"rows": [[1.5]]}}}, 422),
        ({"exercise_id": "rref-1", "resposta": RIGHT, "duracao_s": -1}, 422),
        ({"exercise_id": "aberta-1", "resposta": {}}, 422),
        ({"exercise_id": "quebrado-1", "resposta": RIGHT}, 500),
    ],
)
async def test_attempt_errors_are_not_recorded(
    client: AsyncClient,
    session: AsyncSession,
    register: RegisterFn,
    exercises: None,
    payload: dict[str, Any],
    status: int,
) -> None:
    headers = await register()
    r = await client.post("/attempts", headers=headers, json=payload)
    assert r.status_code == status
    assert await session.scalar(select(Attempt)) is None


# ---------- resolução ----------


async def test_solution_requires_auth(client: AsyncClient, exercises: None) -> None:
    assert (await client.get("/exercises/rref-1/resolucao")).status_code == 401


async def test_solution_with_lab_link(
    client: AsyncClient, register: RegisterFn, exercises: None
) -> None:
    headers = await register()
    r = await client.get("/exercises/rref-1/resolucao", headers=headers)
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["exercise_id"] == "rref-1"
    assert "Forma escalonada reduzida" in body["resolucao_md"]
    assert body["lab"]["algoritmo"] == "rref"
    # A entrada do link roda no laboratório.
    lab = await client.post("/lab/rref", json=body["lab"]["input"])
    assert lab.status_code == 200, lab.text


@pytest.mark.parametrize(("exercise_id", "status"), [("aberta-1", 422), ("nao-existe", 404)])
async def test_solution_unavailable(
    client: AsyncClient, register: RegisterFn, exercises: None, exercise_id: str, status: int
) -> None:
    headers = await register()
    r = await client.get(f"/exercises/{exercise_id}/resolucao", headers=headers)
    assert r.status_code == status
