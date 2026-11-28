import type { MatrixJson } from "../matrix-text";

/** Um passo como `Step.to_dict()` do `algelab` (índices 0-based, frações em texto).
 * `product` calcula a entrada `entry` do produto A·B; `matrix` é o produto inteiro. */
export interface StepJson {
  op: "swap" | "scale" | "add" | "product";
  rows: number[];
  factor: string | null;
  pivot: [number, number] | null;
  entry?: [number, number] | null;
  matrix: MatrixJson;
  note: string;
}

/** Etapa do passo a passo: um objetivo, explicado em `text` (pt-BR com `$…$`). */
export interface StageJson {
  title: string;
  text: string;
  start: MatrixJson;
  steps: StepJson[];
  /** Só nas etapas de produto: [A, B] de A·B. */
  factors: [MatrixJson, MatrixJson] | null;
}

/** Resposta de `POST /lab/{algoritmo}`. Campos extras dependem do algoritmo. */
export interface LabResult {
  algoritmo: string;
  input: Record<string, unknown>;
  stages: StageJson[];
  steps: StepJson[];
  matrix: MatrixJson;
  conclusion: string;
  pivots?: [number, number][];
  rank?: number;
  invertible?: boolean;
  inverse?: MatrixJson | null;
  result?: MatrixJson;
}

/** Corpo de `POST /lab/{algoritmo}` (ver `LabIn` na API). */
export interface LabInput {
  matrix?: MatrixJson;
  vectors?: string[][];
  w?: string[];
  partida?: string[][];
  chegada?: string[][];
  s?: MatrixJson;
  t?: MatrixJson;
}
