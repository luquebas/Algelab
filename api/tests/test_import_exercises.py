"""Importação das listas para o banco (Postgres real do docker-compose)."""

from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.import_exercises import import_specs, main, read_lists
from app.models import Attempt, Concept, Exercise, ExerciseConcept, User
from app.services.vault_lists import VaultListError

FM = """---
tipo: lista
titulo: "Lista 1"
conceitos: ["[[03 - Sistemas de Equações Lineares 3]]"]
publicar: false
---
"""

LISTA_1 = (
    FM
    + r"""
**2)** Reduza à forma escada reduzida por linha e calcule o posto:

a) $\begin{pmatrix} 1 & 2\\ 2 & 4 \end{pmatrix}$

**4)** Resolva os sistemas.

(a) $\begin{cases} x + 5y = 13\\ 4x + 3y = 1 \end{cases}$

**9)** Prove que a matriz nula tem posto zero.
"""
)

FILE = "Lista 1 (2019.1) - Sistemas Lineares.md"


async def _concepts(session: AsyncSession) -> list[tuple[str, str, int]]:
    rows = (await session.execute(select(Concept.slug, Concept.nota, Concept.ordem))).all()
    return [(r[0], r[1], r[2]) for r in rows]


async def _import(session: AsyncSession, folder: Path):  # type: ignore[no-untyped-def]
    n, specs = read_lists(folder, await _concepts(session))
    return await import_specs(session, n, specs)


async def _ids(session: AsyncSession) -> list[str]:
    return list(await session.scalars(select(Exercise.id).order_by(Exercise.id)))


@pytest.fixture
def vault(tmp_path: Path) -> Path:
    (tmp_path / FILE).write_text(LISTA_1, encoding="utf-8")
    return tmp_path


@pytest.mark.usefixtures("seeded")
async def test_importa_e_reimporta_sem_duplicar(session: AsyncSession, vault: Path) -> None:
    r = await _import(session, vault)
    assert (r.lists, r.computaveis, r.abertas) == (1, 2, 1)
    assert await _ids(session) == ["lista1-2019-q2a", "lista1-2019-q4a", "lista1-2019-q9"]

    q2a = await session.get(Exercise, "lista1-2019-q2a")
    assert q2a is not None
    assert (q2a.origem, q2a.tipo, q2a.concept_slug) == ("vault", "computavel", "rref")
    rref_2a = {"rows": [["1", "2"], ["0", "0"]], "aug": 0}
    assert q2a.resposta == {"matrix": rref_2a, "rank": 1, "nullity": 1}
    sec = (await session.execute(select(ExerciseConcept.concept_slug, ExerciseConcept.peso))).all()
    assert [tuple(s) for s in sec] == [("posto", 0.5)]

    await _import(session, vault)
    assert await session.scalar(select(func.count()).select_from(Exercise)) == 3
    assert await session.scalar(select(func.count()).select_from(ExerciseConcept)) == 1


@pytest.mark.usefixtures("seeded")
async def test_reimportar_atualiza_o_enunciado(session: AsyncSession, vault: Path) -> None:
    await _import(session, vault)
    (vault / FILE).write_text(LISTA_1.replace("x + 5y = 13", "x + 5y = 6"), encoding="utf-8")
    await _import(session, vault)
    session.expire_all()
    q4a = await session.get(Exercise, "lista1-2019-q4a")
    assert q4a is not None
    assert "x + 5y = 6" in q4a.enunciado_md
    # x + 5y = 6, 4x + 3y = 1 → x = -13/17, y = 23/17 (conferido com SymPy).
    assert q4a.resposta == {"kind": "SPD", "particular": ["-13/17", "23/17"], "directions": []}


@pytest.mark.usefixtures("seeded")
async def test_questao_removida_sai_se_nao_tem_tentativas(
    session: AsyncSession, vault: Path
) -> None:
    await _import(session, vault)
    user = User(email="a@example.com", nome="A", password_hash="x")
    session.add(user)
    await session.flush()
    session.add(
        Attempt(
            user_id=user.id,
            exercise_id="lista1-2019-q9",
            concept_slug="matrizes",
            resposta={"self_assessment": True},
            correto=True,
        )
    )
    await session.commit()

    sem_q4_e_q9 = LISTA_1.split("**4)**")[0]
    (vault / FILE).write_text(sem_q4_e_q9, encoding="utf-8")
    r = await _import(session, vault)
    assert r.removed == ("lista1-2019-q4a",)
    assert r.kept_with_attempts == ("lista1-2019-q9",)
    assert await _ids(session) == ["lista1-2019-q2a", "lista1-2019-q9"]


@pytest.mark.usefixtures("seeded")
async def test_lista_invalida_nao_muda_nada(session: AsyncSession, vault: Path) -> None:
    await _import(session, vault)
    (vault / "Lista 2 (2019.1) - Ruim.md").write_text(
        FM + "**1)** Prove algo. %% conceito: nao-existe %%\n", encoding="utf-8"
    )
    with pytest.raises(VaultListError, match="nao-existe"):
        await _import(session, vault)
    assert await _ids(session) == ["lista1-2019-q2a", "lista1-2019-q4a", "lista1-2019-q9"]


async def test_pasta_vazia(tmp_path: Path) -> None:
    with pytest.raises(VaultListError, match="nenhuma lista"):
        read_lists(tmp_path, [("x", "Aulas/x", 1)])


def test_le_listas_de_varias_pastas(tmp_path: Path) -> None:
    vault, repo = tmp_path / "vault", tmp_path / "repo"
    vault.mkdir()
    repo.mkdir()
    (vault / FILE).write_text(LISTA_1, encoding="utf-8")
    (repo / "Lista 7 (2019.1) - Determinantes.md").write_text(
        FM + "**6)** Calcule $\\det(A^2B^{-1})$. %% conceito: matrizes %%\n", encoding="utf-8"
    )
    concepts = [
        ("matrizes", "Aulas_ALGELIN/03 - Sistemas de Equações Lineares 3", 1),
        ("rref", "Aulas_ALGELIN/03 - Sistemas de Equações Lineares 3", 2),
        ("posto", "Aulas_ALGELIN/03 - Sistemas de Equações Lineares 3", 3),
        ("solucao-parametrica", "Aulas_ALGELIN/03 - Sistemas de Equações Lineares 3", 4),
    ]
    n, specs = read_lists([vault, repo], concepts)
    assert n == 2
    assert [s.id for s in specs] == [
        "lista1-2019-q2a",
        "lista1-2019-q4a",
        "lista1-2019-q9",
        "lista7-2019-q6",
    ]
    assert specs[-1].concept_slug == "matrizes"


def test_main_recusa_pasta_inexistente(tmp_path: Path) -> None:
    assert main(["import_exercises"]) == 2
    assert main(["import_exercises", str(tmp_path), str(tmp_path / "nao-existe")]) == 2
