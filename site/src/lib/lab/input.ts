/**
 * Formulário do laboratório: textos dos campos → corpo de `POST /lab/{algoritmo}`, e o
 * estado do formulário na URL (para compartilhar um exemplo e para os links das aulas).
 */

import { MAX_DIM, MatrixTextError, parseMatrixText, parseScalar } from "../matrix-text";
import { ALGORITHM_INFO, type InputField, type LabAlgorithm } from "./algorithms";
import type { LabInput } from "./types";

export type Texts = Partial<Record<InputField["name"], string>>;

export class InputError extends Error {}

function lines(text: string): string[] {
  return text
    .split(/\r?\n/)
    .map((l) => l.trim())
    .filter(Boolean);
}

/** `1, 2, 3` ou `(1, 2, 3)` → `["1", "2", "3"]`. */
export function parseVectorText(text: string, label: string): string[] {
  const parts = text
    .replace(/[()]/g, " ")
    .split(/[\s,;]+/)
    .filter(Boolean);
  if (parts.length === 0) throw new InputError(`${label}: está vazio`);
  if (parts.length > MAX_DIM) throw new InputError(`${label}: no máximo ${MAX_DIM} coordenadas`);
  try {
    return parts.map(parseScalar);
  } catch (e) {
    throw new InputError(`${label}: ${(e as MatrixTextError).message}`);
  }
}

/** Um vetor por linha; todos com o mesmo número de coordenadas. */
export function parseVectorsText(text: string, label: string): string[][] {
  const vs = lines(text).map((l, i) => parseVectorText(l, `${label}, linha ${i + 1}`));
  if (vs.length === 0) throw new InputError(`${label}: escreva ao menos um vetor`);
  if (vs.length > MAX_DIM) throw new InputError(`${label}: no máximo ${MAX_DIM} vetores`);
  if (vs.some((v) => v.length !== vs[0]!.length)) {
    throw new InputError(`${label}: todos os vetores precisam ter o mesmo número de coordenadas`);
  }
  return vs;
}

/** Monta o corpo da requisição a partir dos textos do formulário. */
export function buildLabInput(alg: LabAlgorithm, texts: Texts): LabInput {
  const out: LabInput = {};
  for (const f of ALGORITHM_INFO[alg].fields) {
    const text = (texts[f.name] ?? "").trim();
    if (!text) {
      if (f.optional) continue;
      throw new InputError(`Preencha: ${f.label}.`);
    }
    if (f.kind === "matrix") {
      try {
        const m = parseMatrixText(text);
        if (f.name === "matrix") out.matrix = m;
        else if (f.name === "s") out.s = m;
        else out.t = m;
      } catch (e) {
        throw new InputError(`${f.label}: ${(e as Error).message}`);
      }
    } else if (f.kind === "vector") {
      out.w = parseVectorText(text, f.label);
    } else {
      const vs = parseVectorsText(text, f.label);
      if (f.name === "partida") out.partida = vs;
      else if (f.name === "chegada") out.chegada = vs;
      else out.vectors = vs;
    }
  }
  return out;
}

/** Textos iniciais (exemplo da aula) de um algoritmo. */
export function initialTexts(alg: LabAlgorithm): Texts {
  return Object.fromEntries(ALGORITHM_INFO[alg].fields.map((f) => [f.name, f.initial]));
}

/** Campos do formulário na URL: `in=<JSON em base64url>`. */
export function encodeTexts(texts: Texts): string {
  const bytes = new TextEncoder().encode(JSON.stringify(texts));
  let bin = "";
  bytes.forEach((b) => (bin += String.fromCharCode(b)));
  return btoa(bin).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, "");
}

export function decodeTexts(param: string): Texts {
  const bin = atob(param.replace(/-/g, "+").replace(/_/g, "/"));
  const data: unknown = JSON.parse(new TextDecoder().decode(Uint8Array.from(bin, (c) => c.charCodeAt(0))));
  if (!data || typeof data !== "object" || Array.isArray(data)) throw new InputError("parâmetro 'in' inválido");
  const out: Texts = {};
  for (const [k, v] of Object.entries(data)) {
    if (typeof v === "string" && ["matrix", "vectors", "w", "partida", "chegada", "s", "t"].includes(k)) {
      out[k as InputField["name"]] = v;
    }
  }
  return out;
}
