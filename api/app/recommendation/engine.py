"""Regra de recomendação v1 (``docs/recomendacao.md``, seção 2), sem banco.

Reproduz ``docs/recomendacao_ref.py``: os cenários A–D e históricos aleatórios são
comparados com a referência nos testes. Aqui só entra o que já foi lido do banco: o grafo
e o domínio do usuário em cada conceito.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable, Mapping
from dataclasses import dataclass

from app.recommendation.mastery import NO_DATA, MasteryValue
from app.recommendation.params import DIAGNOSTICO_N, DIST_DECAY, MAX_DEPTH

WEAK = ("fraco", "sem_dados")
READY = ("em_progresso", "dominado")


@dataclass(frozen=True)
class ConceptNode:
    titulo: str
    ordem: int


@dataclass(frozen=True)
class ConceptGraph:
    concepts: Mapping[str, ConceptNode]
    prereqs: Mapping[str, Mapping[str, float]]  # conceito → {pré-requisito: peso}

    def by_order(self) -> list[str]:
        return sorted(self.concepts, key=lambda s: self.concepts[s].ordem)

    def titulo(self, slug: str) -> str:
        return self.concepts[slug].titulo


@dataclass(frozen=True)
class Suggestion:
    kind: str  # voltar | diagnosticar | revisar | avancar
    concept: str
    reason: str
    dificuldade: int | None = None  # dificuldade sugerida dos exercícios
    quantidade: int | None = None  # quantos exercícios (DIAGNOSTICAR)


def _pct(x: float) -> str:
    return f"{round(x * 100)}%"


def ancestors(graph: ConceptGraph, slug: str) -> dict[str, tuple[int, float]]:
    """``{ancestral: (distância, peso do caminho mais forte)}`` até ``MAX_DEPTH`` níveis.

    BFS nas arestas reversas; a distância guardada é a do caminho de maior peso (produto
    dos pesos), como na implementação de referência."""
    best: dict[str, tuple[int, float]] = {}
    queue: deque[tuple[str, int, float]] = deque([(slug, 0, 1.0)])
    while queue:
        cur, d, w = queue.popleft()
        if d >= MAX_DEPTH:
            continue
        for p, peso in graph.prereqs.get(cur, {}).items():
            cand = (d + 1, w * peso)
            if p not in best or cand[1] > best[p][1]:
                best[p] = cand
                queue.append((p, d + 1, w * peso))
    return best


def frontier(graph: ConceptGraph, mastery: Mapping[str, MasteryValue]) -> str | None:
    """Primeiro conceito, na ordem do curso, ainda não dominado e com todos os
    pré-requisitos em progresso ou dominados."""
    m = _lookup(mastery)
    for s in graph.by_order():
        if m(s).level == "dominado":
            continue
        if all(m(p).level in READY for p in graph.prereqs.get(s, {})):
            return s
    return None


def _lookup(mastery: Mapping[str, MasteryValue]) -> Callable[[str], MasteryValue]:
    """Domínio de um conceito; sem tentativas é ``sem_dados``."""
    return lambda s: mastery.get(s, NO_DATA)


def recommend(
    graph: ConceptGraph,
    target: str | None,
    last_correct: bool,
    mastery: Mapping[str, MasteryValue],
    dificuldade: int | None = None,
) -> Suggestion:
    """Recomendação depois de uma tentativa em ``target``.

    ``target=None`` (usuário sem tentativas) vai direto para a fronteira do curso.
    ``dificuldade`` é a do exercício tentado: REVISAR sugere uma abaixo dela."""
    m = _lookup(mastery)

    if target is not None and (not last_correct or m(target).level == "fraco"):
        alvo = graph.titulo(target)
        anc = ancestors(graph, target)
        weak = {a: v for a, v in anc.items() if m(a).level in WEAK}
        # Raízes fracas: ancestrais fracos sem ancestral fraco (volta à origem do problema).
        roots = {a: v for a, v in weak.items() if not any(b in weak for b in ancestors(graph, a))}
        if roots:

            def priority(a: str) -> tuple[float, int]:
                d, w = roots[a]
                return ((1 - m(a).score) * w * DIST_DECAY ** (d - 1), -graph.concepts[a].ordem)

            best = max(roots, key=priority)
            pre = graph.titulo(best)
            motivo = "Você errou" if not last_correct else "Seu acerto está baixo em"
            if m(best).level == "sem_dados":
                return Suggestion(
                    "diagnosticar",
                    best,
                    f"{motivo} {alvo}. Ainda não há dados suficientes sobre o pré-requisito "
                    f"{pre}: faça {DIAGNOSTICO_N} exercícios curtos dele.",
                    dificuldade=1,
                    quantidade=DIAGNOSTICO_N,
                )
            return Suggestion(
                "voltar",
                best,
                f"{motivo} {alvo}. Seu acerto em {pre} (pré-requisito) está em "
                f"{_pct(m(best).score)}: revise-o antes de continuar.",
            )
        menor = max(1, dificuldade - 1) if dificuldade is not None else 1
        return Suggestion(
            "revisar",
            target,
            f"Os pré-requisitos de {alvo} estão em dia, mas seu acerto nele está em "
            f"{_pct(m(target).score)}: pratique mais com exercícios mais simples.",
            dificuldade=menor,
        )

    nxt = frontier(graph, mastery)
    if nxt is None:
        fallback = target if target is not None else graph.by_order()[-1]
        return Suggestion(
            "revisar", fallback, "Todos os conceitos estão dominados: hora de revisar."
        )
    titulo = graph.titulo(nxt)
    prereqs = graph.prereqs.get(nxt, {})
    if not prereqs:
        motivo = f"{titulo} não tem pré-requisitos e é o próximo passo do curso."
    else:
        weakest = min(prereqs, key=lambda p: m(p).score)
        motivo = (
            f"Os pré-requisitos de {titulo} estão em dia (o mais baixo, "
            f"{graph.titulo(weakest)}, em {_pct(m(weakest).score)}): é o próximo passo do curso."
        )
    if target is not None and last_correct:
        motivo = f"Você acertou {graph.titulo(target)}. {motivo}"
    return Suggestion("avancar", nxt, motivo)
