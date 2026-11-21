"""Implementação de referência da recomendação v1 (regras sobre o grafo de pré-requisitos).

Serve como especificação executável para o backend: a versão de produção deve
reproduzir os mesmos resultados nos cenários de teste no fim deste arquivo.

Uso:  uv run python docs/recomendacao_ref.py content/concepts.yaml
"""

from __future__ import annotations

import sys
from collections import deque
from dataclasses import dataclass
from graphlib import TopologicalSorter

import yaml

# ----- Parâmetros (ver docs/recomendacao.md) -----
DECAY = 0.85        # peso da tentativa k-ésima mais antiga: DECAY**k
PRIOR = 0.5         # domínio presumido sem dados
PRIOR_N = 2.0       # força do prior, em "tentativas fictícias"
MIN_EVIDENCE = 3.0  # abaixo disso o domínio é "sem dados"
FRACO = 0.6         # < 0.6 → fraco
DOMINADO = 0.8      # ≥ 0.8 → dominado
DIST_DECAY = 0.7    # penalidade por nível de distância no grafo
MAX_DEPTH = 4       # até quantos níveis voltar
DIAGNOSTICO_N = 4   # exercícios do DIAGNOSTICAR: 4 tentativas dão evidência 3,19 ≥ MIN_EVIDENCE (3 dariam 2,57)


@dataclass(frozen=True)
class Mastery:
    score: float
    evidence: float

    @property
    def level(self) -> str:
        if self.evidence < MIN_EVIDENCE:
            return "sem_dados"
        if self.score < FRACO:
            return "fraco"
        if self.score < DOMINADO:
            return "em_progresso"
        return "dominado"


def load_graph(path: str):
    with open(path, encoding="utf-8") as f:
        data = yaml.safe_load(f)["concepts"]
    concepts = {c["slug"]: c for c in data}
    prereqs = {c["slug"]: {p["slug"]: p["peso"] for p in c["prereqs"]} for c in data}
    # validações do seed
    for slug, ps in prereqs.items():
        for p in ps:
            assert p in concepts, f"{slug}: pré-requisito inexistente {p}"
            assert concepts[p]["ordem"] < concepts[slug]["ordem"], (
                f"ordem inconsistente: {p} ({concepts[p]['ordem']}) → {slug} ({concepts[slug]['ordem']})"
            )
    order = list(TopologicalSorter({s: set(ps) for s, ps in prereqs.items()}).static_order())  # falha se houver ciclo
    return concepts, prereqs, order


def mastery(results: list[bool]) -> Mastery:
    """results em ordem cronológica (mais antiga primeiro)."""
    n = len(results)
    w = [DECAY ** (n - 1 - i) for i in range(n)]
    hits = sum(wi for wi, r in zip(w, results) if r)
    ev = sum(w)
    return Mastery((hits + PRIOR * PRIOR_N) / (ev + PRIOR_N), ev)


def ancestors(slug: str, prereqs) -> dict[str, tuple[int, float]]:
    """{ancestral: (distância, peso do caminho mais forte)} por BFS reverso."""
    best: dict[str, tuple[int, float]] = {}
    q = deque([(slug, 0, 1.0)])
    while q:
        cur, d, w = q.popleft()
        if d >= MAX_DEPTH:
            continue
        for p, peso in prereqs[cur].items():
            cand = (d + 1, w * peso)
            if p not in best or cand[1] > best[p][1]:
                best[p] = cand
                q.append((p, d + 1, w * peso))
    return best


def recommend(target: str, last_correct: bool, history: dict[str, list[bool]], concepts, prereqs, order):
    m = {s: mastery(history.get(s, [])) for s in concepts}

    # 1) Errou (ou vai mal) num conceito → procurar a raiz fraca nos pré-requisitos
    if not last_correct or m[target].level == "fraco":
        anc = ancestors(target, prereqs)
        weak = {a: v for a, v in anc.items() if m[a].level in ("fraco", "sem_dados")}
        # raízes fracas: ancestrais fracos que não têm, eles mesmos, ancestral fraco
        roots = {a: v for a, v in weak.items() if not any(b in weak for b in ancestors(a, prereqs))}
        if roots:
            def prio(a):
                d, w = roots[a]
                gap = 1 - m[a].score
                return gap * w * DIST_DECAY ** (d - 1)
            best = max(roots, key=lambda a: (prio(a), -concepts[a]["ordem"]))
            mm = m[best]
            if mm.level == "sem_dados":
                return ("diagnosticar", best, f"Você errou {concepts[target]['titulo']}. "
                        f"Ainda não há dados suficientes sobre o pré-requisito "
                        f"{concepts[best]['titulo']}: faça {DIAGNOSTICO_N} exercícios curtos dele.")
            return ("voltar", best, f"Você errou {concepts[target]['titulo']}. "
                    f"Seu acerto em {concepts[best]['titulo']} (pré-requisito) está em "
                    f"{mm.score:.0%}: revise-o antes de continuar.")
        return ("revisar", target, f"Os pré-requisitos de {concepts[target]['titulo']} estão ok; "
                "pratique mais este conceito com exercícios mais simples.")

    # 2) Indo bem → próximo conceito da fronteira (pré-requisitos ≥ FRACO), na ordem do curso
    for s in sorted(concepts, key=lambda s: concepts[s]["ordem"]):
        if m[s].level == "dominado":
            continue
        if all(m[p].level in ("em_progresso", "dominado") for p in prereqs[s]):
            return ("avancar", s, f"Pré-requisitos de {concepts[s]['titulo']} dominados; próximo passo do curso.")
    return ("revisar", target, "Tudo dominado: revisão espaçada.")


if __name__ == "__main__":
    concepts, prereqs, order = load_graph(sys.argv[1] if len(sys.argv) > 1 else "content/concepts.yaml")
    print(f"{len(concepts)} conceitos, {sum(len(p) for p in prereqs.values())} arestas, sem ciclos.")
    print("Ordem topológica:", " → ".join(order[:8]), "…")

    ok = [True] * 8
    base = {s: ok for s in ["equacao-linear", "sistemas-lineares", "operacoes-elementares",
                            "escalonamento", "matrizes", "gauss", "rref",
                            "solucao-parametrica", "posto", "teorema-do-posto",
                            "sistemas-homogeneos", "espacos-vetoriais", "subespacos",
                            "combinacao-linear", "conjunto-gerado", "conjunto-gerador"]}

    cenarios = {
        "A) 40% em dependência linear, errando base e dimensão": (
            "base-e-dimensao", False,
            {**base, "dependencia-linear": [True, False, True, False, False, True, False, False, True, False],
             "base-e-dimensao": [False, False]}),
        "B) raiz mais funda: posto fraco, dependência fraca, erro em núcleo/imagem": (
            "nucleo-e-imagem", False,
            {**base, "posto": [True, False, False, True, False], "teorema-do-posto": [False, True, False, False],
             "sistemas-homogeneos": [False, False, True], "dependencia-linear": [False, True, False, False],
             "base-e-dimensao": [True, False, False], "transformacoes-lineares": ok}),
        "C) errou mas pré-requisitos ok": ("base-e-dimensao", False,
            {**base, "dependencia-linear": ok, "base-e-dimensao": [True, False, True, False]}),
        "D) acertou e vai bem": ("conjunto-gerado", True, base),
    }
    for nome, (alvo, acertou, hist) in cenarios.items():
        tipo, conceito, motivo = recommend(alvo, acertou, hist, concepts, prereqs, order)
        print(f"\n{nome}\n  → {tipo.upper()}: {conceito}\n    {motivo}")
