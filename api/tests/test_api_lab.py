"""POST /lab/{algoritmo} e /health (sem banco)."""

from pathlib import Path

import pytest
import yaml
from httpx import AsyncClient

from algelab import Matrix, Step, replay
from app.services.lab import ALGORITHMS

CONCEPTS_YAML = Path(__file__).resolve().parents[2] / "content" / "concepts.yaml"


async def test_health(lab_client: AsyncClient) -> None:
    r = await lab_client.get("/health")
    assert r.json() == {"status": "ok"}


async def test_cors_allows_site_origin_only(lab_client: AsyncClient) -> None:
    preflight = {"Access-Control-Request-Method": "POST"}
    ok = await lab_client.options(
        "/lab/rref", headers={**preflight, "Origin": "http://localhost:4321"}
    )
    assert ok.headers.get("access-control-allow-origin") == "http://localhost:4321"
    other = await lab_client.options(
        "/lab/rref", headers={**preflight, "Origin": "https://malicioso.example"}
    )
    assert "access-control-allow-origin" not in other.headers


def test_lab_algorithms_exist_in_graph() -> None:
    data = yaml.safe_load(CONCEPTS_YAML.read_text(encoding="utf-8"))
    algoritmos = {c["algoritmo"] for c in data["concepts"] if c.get("algoritmo")}
    assert set(ALGORITHMS) <= algoritmos


async def test_lab_rref_returns_replayable_steps(lab_client: AsyncClient) -> None:
    payload = {"rows": [[2, 1, -2, 10], [3, 2, 2, 1]], "aug": 1}
    r = await lab_client.post("/lab/rref", json={"matrix": payload})
    assert r.status_code == 200
    body = r.json()
    assert body["algoritmo"] == "rref"
    assert body["matrix"] == {"rows": [["1", "0", "-6", "19"], ["0", "1", "10", "-28"]], "aug": 1}
    steps = [Step.from_dict(s) for s in body["steps"]]
    assert replay(Matrix.from_json(payload), steps) == Matrix.from_json(body["matrix"])


async def test_lab_escalonamento_e_posto(lab_client: AsyncClient) -> None:
    payload = {"rows": [[1, 2, -3, -1], [3, -1, 2, 7], [5, 3, -4, 2]], "aug": 1}
    r = await lab_client.post("/lab/escalonamento", json={"matrix": payload})
    assert [s["note"].split(":")[0] for s in r.json()["steps"]] == [
        "L2 → L2 - 3L1",
        "L3 → L3 - 5L1",
        "L3 → L3 - L2",
    ]
    r = await lab_client.post("/lab/posto", json={"matrix": payload})
    assert r.json()["rank"] == 3


async def test_lab_inversa(lab_client: AsyncClient) -> None:
    r = await lab_client.post(
        "/lab/inversa-gauss-jordan", json={"matrix": {"rows": [[2, -5], [-1, 3]]}}
    )
    assert r.json()["invertible"] is True
    assert r.json()["inverse"] == {"rows": [["3", "5"], ["1", "2"]], "aug": 0}
    r = await lab_client.post(
        "/lab/inversa-gauss-jordan", json={"matrix": {"rows": [[1, 1], [1, 1]]}}
    )
    assert r.json()["invertible"] is False
    assert r.json()["inverse"] is None


async def test_lab_unknown_algorithm(lab_client: AsyncClient) -> None:
    r = await lab_client.post("/lab/determinante", json={"matrix": {"rows": [[1]]}})
    assert r.status_code == 404
    assert "rref" in r.json()["detail"]


@pytest.mark.parametrize(
    "matrix",
    [
        {"rows": [[1, 2], [3]]},
        {"rows": [[1.5]]},
        {"rows": [[1] * 11]},
        {"rows": [["1/0"]]},
    ],
)
async def test_lab_invalid_matrix(lab_client: AsyncClient, matrix: dict[str, object]) -> None:
    r = await lab_client.post("/lab/rref", json={"matrix": matrix})
    assert r.status_code == 422


async def test_lab_inversa_nao_quadrada(lab_client: AsyncClient) -> None:
    r = await lab_client.post("/lab/inversa-gauss-jordan", json={"matrix": {"rows": [[1, 2]]}})
    assert r.status_code == 422
    assert "quadradas" in r.json()["detail"]
