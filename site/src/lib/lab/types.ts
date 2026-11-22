import type { MatrixJson } from "../matrix-text";

/** Um passo como `Step.to_dict()` do `algelab` (índices 0-based, frações em texto). */
export interface StepJson {
  op: "swap" | "scale" | "add";
  rows: number[];
  factor: string | null;
  pivot: [number, number] | null;
  matrix: MatrixJson;
  note: string;
}

/** Resposta de `POST /lab/{algoritmo}`. Campos extras dependem do algoritmo. */
export interface LabResult {
  algoritmo: string;
  input: MatrixJson;
  matrix: MatrixJson;
  steps: StepJson[];
  pivots?: [number, number][];
  rank?: number;
  invertible?: boolean;
  inverse?: MatrixJson | null;
}
