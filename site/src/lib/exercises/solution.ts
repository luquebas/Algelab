/**
 * Link "Resolver no laboratório": a entrada que a API devolve com a resolução
 * (`GET /exercises/{id}/resolucao`, no formato de `POST /lab/{algoritmo}`) vira os textos
 * do formulário do laboratório, na URL `?alg=…&in=…`. O laboratório lê esses parâmetros e
 * roda sozinho (ver `Lab.tsx`).
 */

import { isLabAlgorithm } from "../lab/algorithms";
import { encodeTexts, type Texts } from "../lab/input";
import type { LabInput } from "../lab/types";
import { matrixToText } from "../matrix-text";

const vectorsText = (vs: string[][]) => vs.map((v) => v.join(", ")).join("\n");

/** Corpo de `POST /lab/{algoritmo}` → textos do formulário do laboratório. */
export function labInputToTexts(input: LabInput): Texts {
  const texts: Texts = {};
  if (input.matrix) texts.matrix = matrixToText(input.matrix);
  if (input.vectors) texts.vectors = vectorsText(input.vectors);
  if (input.w) texts.w = input.w.join(", ");
  if (input.partida) texts.partida = vectorsText(input.partida);
  if (input.chegada) texts.chegada = vectorsText(input.chegada);
  if (input.s) texts.s = matrixToText(input.s);
  if (input.t) texts.t = matrixToText(input.t);
  return texts;
}

/**
 * URL do laboratório com o exercício já preenchido, ou `null` se o algoritmo não existe no
 * site. Campos que o algoritmo deixa vazios (ex.: a matriz na mudança de base) vão vazios,
 * e não com o exemplo da aula.
 */
export function labHref(base: string, lab: { algoritmo: string; input: LabInput } | null): string | null {
  if (!lab || !isLabAlgorithm(lab.algoritmo)) return null;
  const texts: Texts = { matrix: "", vectors: "", w: "", partida: "", chegada: "", s: "", t: "", ...labInputToTexts(lab.input) };
  const params = new URLSearchParams({ alg: lab.algoritmo, in: encodeTexts(texts) });
  return `${base}lab/?${params.toString()}`;
}
