import { scalarToLatex, type MatrixJson } from "../matrix-text";
import type { LabResult, StageJson, StepJson } from "./types";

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

/** Fator de um produto: negativos e frações entre parênteses. */
function factor(s: string): string {
  const t = scalarToLatex(s);
  return negative(s) || s.includes("/") ? `(${t})` : t;
}

/** `c_{21} = 2 \cdot 1 + 5 \cdot 1 = 7`: a conta da entrada calculada no passo. */
export function productLatex(step: StepJson, factors: [MatrixJson, MatrixJson]): string {
  const [i, j] = step.entry!;
  const [a, b] = factors;
  const terms = a.rows[i]!.map((x, k) => `${factor(x)} \\cdot ${factor(b.rows[k]![j]!)}`).join(" + ");
  return `c_{${i + 1}${j + 1}} = ${terms} = ${scalarToLatex(step.factor!)}`;
}

/** Operação na notação das aulas: `L_2 \to L_2 - 3L_1`, ou a conta de `c_{ij}`. */
export function stepToLatex(step: StepJson, factors?: [MatrixJson, MatrixJson] | null): string {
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
    case "product": {
      if (factors) return productLatex(step, factors);
      const [r, c] = step.entry!;
      return `c_{${r + 1}${c + 1}} = ${scalarToLatex(step.factor!)}`;
    }
  }
}

/** Linhas que a operação alterou (para destacar). */
export function changedRows(step: StepJson): number[] {
  if (step.op === "product") return [];
  return step.op === "swap" ? [...step.rows] : [step.rows[0]!];
}

/** Um quadro da navegação: a apresentação de uma etapa (`step = null`) ou um passo. */
export interface Frame {
  stage: number;
  step: StepJson | null;
  /** Número do passo entre todos os passos (1-based); 0 na apresentação. */
  stepNumber: number;
}

export function frames(result: LabResult): Frame[] {
  const out: Frame[] = [];
  let n = 0;
  result.stages.forEach((stage, s) => {
    out.push({ stage: s, step: null, stepNumber: 0 });
    for (const step of stage.steps) out.push({ stage: s, step, stepNumber: ++n });
  });
  return out;
}

/** O que a tela mostra no quadro `index`. */
export interface View {
  index: number;
  /** Último índice válido. */
  last: number;
  frame: Frame;
  stage: StageJson;
  matrix: MatrixJson;
  /** Nas etapas de produto: quantas entradas (linha a linha) já foram calculadas. */
  revealed: number | null;
}

export function viewAt(result: LabResult, index: number): View {
  const all = frames(result);
  const k = clampStep(index, all.length - 1);
  const frame = all[k]!;
  const stage = result.stages[frame.stage]!;
  const matrix = frame.step ? frame.step.matrix : stage.start;
  let revealed: number | null = null;
  if (stage.factors) {
    const ncols = matrix.rows[0]?.length ?? 0;
    revealed = frame.step?.entry ? frame.step.entry[0] * ncols + frame.step.entry[1] + 1 : 0;
  }
  return { index: k, last: all.length - 1, frame, stage, matrix, revealed };
}

export function clampStep(index: number, last: number): number {
  return Math.max(0, Math.min(last, Math.trunc(index)));
}

/** Teclas de navegação: ←/→ um quadro, Home/End início e fim. `null` se a tecla não navega. */
export function navigate(key: string, index: number, last: number): number | null {
  switch (key) {
    case "ArrowLeft":
      return clampStep(index - 1, last);
    case "ArrowRight":
      return clampStep(index + 1, last);
    case "Home":
      return 0;
    case "End":
      return last;
    default:
      return null;
  }
}

/** Rótulo do contador: "Etapa 1 de 2 · passo 3 de 9". */
export function progressLabel(result: LabResult, view: View): string {
  const total = result.steps.length;
  const stages = result.stages.length;
  const stage = stages > 1 ? `Etapa ${view.frame.stage + 1} de ${stages}` : "";
  const step = view.frame.step ? `passo ${view.frame.stepNumber} de ${total}` : "apresentação";
  return stage ? `${stage} · ${step}` : view.frame.step ? `Passo ${view.frame.stepNumber} de ${total}` : "Início";
}
