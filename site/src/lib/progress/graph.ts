/**
 * Grafo de pré-requisitos colorido pelo domínio, para o painel de progresso (Cytoscape).
 *
 * Posições em camadas, calculadas aqui (layout "preset"): a coluna é a profundidade do
 * conceito no DAG (caminho mais longo desde um conceito sem pré-requisitos) e, dentro da
 * coluna, os conceitos seguem a ordem do curso. Assim o grafo se lê da esquerda (base)
 * para a direita (avançado), como o curso.
 */

import type { ConceptProgress, Graph, Level } from "../api/client";

export const LEVELS: Level[] = ["dominado", "em_progresso", "fraco", "sem_dados"];

export const LEVEL_LABELS: Record<Level, string> = {
  dominado: "Dominado",
  em_progresso: "Em progresso",
  fraco: "Fraco",
  sem_dados: "Sem dados",
};

export const COL_GAP = 210;
export const ROW_GAP = 74;

/** Profundidade de cada conceito: 0 sem pré-requisitos; senão 1 + a maior dos pré-requisitos. */
export function depths(graph: Graph): Map<string, number> {
  const prereqs = new Map<string, string[]>(graph.nodes.map((n) => [n.slug, []]));
  for (const e of graph.edges) prereqs.get(e.concept_slug)?.push(e.prereq_slug);
  const depth = new Map<string, number>();
  // `order` é topológica (o seed garante): pré-requisitos vêm antes.
  for (const slug of graph.order) {
    const ps = prereqs.get(slug) ?? [];
    depth.set(slug, ps.length ? 1 + Math.max(...ps.map((p) => depth.get(p) ?? 0)) : 0);
  }
  return depth;
}

export function positions(graph: Graph): Map<string, { x: number; y: number }> {
  const depth = depths(graph);
  const columns = new Map<number, { slug: string; ordem: number }[]>();
  for (const n of graph.nodes) {
    const d = depth.get(n.slug) ?? 0;
    columns.set(d, [...(columns.get(d) ?? []), { slug: n.slug, ordem: n.ordem }]);
  }
  const out = new Map<string, { x: number; y: number }>();
  for (const [d, col] of columns) {
    col.sort((a, b) => a.ordem - b.ordem);
    const top = -((col.length - 1) * ROW_GAP) / 2; // cada coluna centrada na vertical
    col.forEach((c, i) => out.set(c.slug, { x: d * COL_GAP, y: top + i * ROW_GAP }));
  }
  return out;
}

export interface NodeData {
  id: string;
  label: string;
  level: Level;
  score: number;
  tentativas: number;
  acertos: number;
}

export interface Elements {
  nodes: { data: NodeData; position: { x: number; y: number } }[];
  edges: { data: { id: string; source: string; target: string; peso: number } }[];
}

export function buildElements(graph: Graph, progress: ConceptProgress[]): Elements {
  const pos = positions(graph);
  const prog = new Map(progress.map((p) => [p.slug, p]));
  return {
    nodes: graph.nodes.map((n) => {
      const p = prog.get(n.slug);
      return {
        data: {
          id: n.slug,
          label: n.titulo,
          level: p?.level ?? "sem_dados",
          score: p?.score ?? 0.5,
          tentativas: p?.tentativas ?? 0,
          acertos: p?.acertos ?? 0,
        },
        position: pos.get(n.slug)!,
      };
    }),
    edges: graph.edges.map((e) => ({
      data: { id: `${e.prereq_slug}->${e.concept_slug}`, source: e.prereq_slug, target: e.concept_slug, peso: e.peso },
    })),
  };
}

/** Quantos conceitos em cada nível (para a legenda e o resumo). */
export function levelCounts(progress: ConceptProgress[]): Record<Level, number> {
  const out: Record<Level, number> = { dominado: 0, em_progresso: 0, fraco: 0, sem_dados: 0 };
  for (const p of progress) out[p.level] += 1;
  return out;
}

/** Taxa de acerto em %, ou `null` sem tentativas. */
export function hitRate(p: Pick<ConceptProgress, "tentativas" | "acertos">): number | null {
  return p.tentativas === 0 ? null : Math.round((100 * p.acertos) / p.tentativas);
}
