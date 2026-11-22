import { scalarToLatex } from "../matrix-text";
import type { LabResult, StepJson } from "./types";

const row = (i: number) => `L_{${i + 1}}`;

function negative(s: string): boolean {
  return s.startsWith("-");
}

function abs(s: string): string {
  return negative(s) ? s.slice(1) : s;
}

/** `β` como coeficiente: `1` some, `-1` vira `-`. */
function coefficient(s: string): string {
  if (s === "1") return "";
  if (s === "-1") return "-";
  return scalarToLatex(s);
}

/** Operação elementar na notação das aulas: `L_2 \to L_2 - 3L_1`. */
export function stepToLatex(step: StepJson): string {
  const [i, j] = step.rows as [number, number];
  switch (step.op) {
    case "swap":
      return `${row(i)} \\leftrightarrow ${row(j)}`;
    case "scale":
      return `${row(i)} \\to ${coefficient(step.factor!)}${row(i)}`;
    case "add": {
      const f = step.factor!;
      const sign = negative(f) ? "-" : "+";
      const mag = abs(f) === "1" ? "" : scalarToLatex(abs(f));
      return `${row(i)} \\to ${row(i)} ${sign} ${mag}${row(j)}`;
    }
  }
}

/** Linhas que a operação alterou (para destacar). */
export function changedRows(step: StepJson): number[] {
  return step.op === "swap" ? [...step.rows] : [step.rows[0]!];
}

/** Estado exibido no passo `index`: 0 é a matriz inicial; `k` é depois do k-ésimo passo. */
export interface View {
  index: number;
  total: number;
  matrix: LabResult["matrix"];
  step: StepJson | null;
}

export function viewAt(result: LabResult, index: number): View {
  const total = result.steps.length;
  const k = clampStep(index, total);
  const step = k === 0 ? null : result.steps[k - 1]!;
  return { index: k, total, matrix: step ? step.matrix : initialMatrix(result), step };
}

/** Matriz em que os passos operam: na inversa é `[A | I]`; nos demais, a própria entrada. */
export function initialMatrix(result: LabResult): LabResult["input"] {
  if (result.algoritmo !== "inversa-gauss-jordan") return result.input;
  const n = result.input.rows.length;
  return {
    rows: result.input.rows.map((r, i) => [...r, ...Array.from({ length: n }, (_, j) => (i === j ? "1" : "0"))]),
    aug: n,
  };
}

export function clampStep(index: number, total: number): number {
  return Math.max(0, Math.min(total, Math.trunc(index)));
}

/** Teclas de navegação: ←/→ um passo, Home/End início e fim. `null` se a tecla não navega. */
export function navigate(key: string, index: number, total: number): number | null {
  switch (key) {
    case "ArrowLeft":
      return clampStep(index - 1, total);
    case "ArrowRight":
      return clampStep(index + 1, total);
    case "Home":
      return 0;
    case "End":
      return total;
    default:
      return null;
  }
}

/** Resumo do resultado em pt-BR, conforme o algoritmo. */
export function summary(result: LabResult): string {
  const n = result.steps.length;
  const ops = n === 1 ? "1 operação elementar" : `${n} operações elementares`;
  switch (result.algoritmo) {
    case "posto": {
      // Posto = número de linhas não nulas da forma escalonada (um pivô por linha).
      const r = result.rank ?? 0;
      const linhas = r === 1 ? "1 linha não nula" : `${r} linhas não nulas`;
      return `Posto = ${r}: a forma escalonada tem ${linhas}. Escalonamento feito com ${ops}.`;
    }
    case "inversa-gauss-jordan":
      return result.invertible ? `A matriz é invertível (${ops}).` : `A matriz não é invertível (${ops}).`;
    case "rref":
      return `Forma escalonada reduzida obtida com ${ops}.`;
    default:
      return `Forma escalonada obtida com ${ops}.`;
  }
}
