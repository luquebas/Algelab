/**
 * Apresentação das recomendações (o servidor decide; aqui só o texto e o link).
 */

import type { Recommendation, RecommendationKind } from "./api/client";

export const KIND_LABELS: Record<RecommendationKind, string> = {
  voltar: "Volte a um pré-requisito",
  diagnosticar: "Teste um pré-requisito",
  revisar: "Revise este conceito",
  avancar: "Próximo passo",
};

/** Página de exercícios do conceito recomendado, com a dificuldade sugerida (se houver). */
export function recommendationHref(base: string, rec: Pick<Recommendation, "concept_slug" | "dificuldade">): string {
  const root = base.endsWith("/") ? base : `${base}/`;
  const q = rec.dificuldade ? `?dificuldade=${rec.dificuldade}` : "";
  return `${root}exercicios/${encodeURIComponent(rec.concept_slug)}/${q}`;
}

/** Texto do botão que segue a recomendação. `here`: é para o conceito da página atual. */
export function actionLabel(rec: Pick<Recommendation, "kind" | "titulo" | "quantidade">, here = false): string {
  if (rec.kind === "revisar" && here) return "Praticar com exercícios mais simples";
  if (rec.kind === "diagnosticar" && rec.quantidade) return `Fazer ${rec.quantidade} exercícios de ${rec.titulo}`;
  return `Ir para ${rec.titulo}`;
}

/** Dificuldade vinda de `?dificuldade=` (1–3), ou `null` se ausente ou inválida. */
export function difficultyFromQuery(search: string): number | null {
  const n = Number(new URLSearchParams(search).get("dificuldade"));
  return Number.isInteger(n) && n >= 1 && n <= 3 ? n : null;
}
