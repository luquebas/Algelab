import { describe, expect, it } from "vitest";
import type { ConceptInfo, ConceptProgress, Graph } from "../api/client";
import { buildElements, COL_GAP, depths, hitRate, levelCounts, positions, ROW_GAP } from "./graph";

function node(slug: string, ordem: number): ConceptInfo {
  return { slug, titulo: slug.toUpperCase(), bloco: 1, ordem, nota: "", algoritmo: null, gerador: false };
}

// a → b → d, a → c → d, e isolado.
const GRAPH: Graph = {
  nodes: [node("a", 1), node("b", 2), node("c", 3), node("d", 4), node("e", 5)],
  edges: [
    { prereq_slug: "a", concept_slug: "b", peso: 1 },
    { prereq_slug: "a", concept_slug: "c", peso: 0.5 },
    { prereq_slug: "b", concept_slug: "d", peso: 1 },
    { prereq_slug: "c", concept_slug: "d", peso: 1 },
  ],
  order: ["a", "e", "b", "c", "d"],
};

function prog(slug: string, level: ConceptProgress["level"], tentativas = 0, acertos = 0): ConceptProgress {
  return { slug, titulo: slug, bloco: 1, ordem: 1, tentativas, acertos, score: 0.5, evidence: 0, level };
}

describe("depths e positions", () => {
  it("profundidade é o caminho mais longo desde a base", () => {
    expect(Object.fromEntries(depths(GRAPH))).toEqual({ a: 0, e: 0, b: 1, c: 1, d: 2 });
  });

  it("colunas pela profundidade, ordem do curso de cima para baixo, centradas", () => {
    const pos = positions(GRAPH);
    expect(pos.get("d")).toEqual({ x: 2 * COL_GAP, y: 0 });
    expect(pos.get("b")!.x).toBe(COL_GAP);
    expect(pos.get("b")!.y).toBeLessThan(pos.get("c")!.y); // b vem antes de c no curso
    expect(pos.get("c")!.y - pos.get("b")!.y).toBe(ROW_GAP);
    expect(pos.get("a")!.y + pos.get("e")!.y).toBe(0); // coluna centrada
  });

  it("pré-requisito sempre à esquerda do conceito", () => {
    const pos = positions(GRAPH);
    for (const e of GRAPH.edges) expect(pos.get(e.prereq_slug)!.x).toBeLessThan(pos.get(e.concept_slug)!.x);
  });
});

describe("buildElements", () => {
  it("nó sem progresso fica sem_dados; arestas com peso", () => {
    const els = buildElements(GRAPH, [prog("b", "fraco", 3, 1)]);
    const b = els.nodes.find((n) => n.data.id === "b")!;
    expect(b.data).toMatchObject({ label: "B", level: "fraco", tentativas: 3, acertos: 1 });
    expect(els.nodes.find((n) => n.data.id === "a")!.data.level).toBe("sem_dados");
    expect(els.edges).toContainEqual({ data: { id: "a->c", source: "a", target: "c", peso: 0.5 } });
    expect(els.nodes).toHaveLength(5);
  });
});

describe("resumos", () => {
  it("contagem por nível", () => {
    expect(levelCounts([prog("a", "fraco"), prog("b", "fraco"), prog("c", "dominado")])).toEqual({
      dominado: 1,
      em_progresso: 0,
      fraco: 2,
      sem_dados: 0,
    });
  });

  it("taxa de acerto", () => {
    expect(hitRate({ tentativas: 0, acertos: 0 })).toBeNull();
    expect(hitRate({ tentativas: 3, acertos: 2 })).toBe(67);
  });
});
