/**
 * Campos de resposta de cada tipo de exercício e a montagem do JSON que a API corrige
 * (formatos em `api/app/services/grading.py` e `grading_spaces.py`). Só valida a forma:
 * quem decide se está certo é o servidor.
 */

import type { Exercise } from "../api/client";
import { MatrixTextError, parseMatrixText, parseScalar, type MatrixJson } from "../matrix-text";

/** `yesno`: escolha Sim/Não (vira booleano). `vector`/`vectors`: `length` coordenadas. */
export type FieldKind = "matrix" | "int" | "kind" | "vector" | "vectors" | "yesno" | "self";

export interface FieldSpec {
  /** Chave no JSON da resposta. */
  name: string;
  label: string;
  kind: FieldKind;
  help?: string;
  /** Número de coordenadas de cada vetor. */
  length?: number;
  /** Pode ficar vazio (lista de vetores vazia, ex.: Ker T = {0}). */
  optional?: boolean;
  /** Campo que só vale com outro campo num valor (ex.: a inversa só se for invertível). */
  showIf?: { field: string; notIn: string[] };
}

export type Fields = Record<string, string>;

export class AnswerError extends Error {}

const MATRIX_HELP = "Uma linha por linha, entradas separadas por espaço, frações como 3/2.";
const VECTORS_HELP = "Um vetor por linha, coordenadas separadas por vírgula.";

/** Número de incógnitas de um exercício de sistema. */
export function variableNames(ex: Exercise): string[] {
  const names = ex.enunciado?.variables;
  if (names?.length) return names;
  const m = ex.enunciado?.matrix as MatrixJson | undefined;
  const n = m ? m.rows[0]!.length - m.aug : 0;
  return Array.from({ length: n }, (_, i) => `x_${i + 1}`);
}

/** Linhas, colunas à esquerda da barra e colunas da matriz do enunciado. */
function shape(ex: Exercise): { rows: number; coef: number } {
  const m = ex.enunciado?.matrix as MatrixJson | undefined;
  if (!m) return { rows: 0, coef: 0 };
  return { rows: m.rows.length, coef: m.rows[0]!.length - m.aug };
}

const onlyIf = (field: string, ...notIn: string[]) => ({ field, notIn: ["", ...notIn] });

export function answerFields(ex: Exercise): FieldSpec[] {
  if (ex.tipo === "aberta") {
    return [{ name: "self", label: "Compare com a sua resolução: você acertou?", kind: "self" }];
  }
  const op = ex.enunciado?.op;
  const partes = ex.enunciado?.partes ?? ["rref"];
  const { rows, coef } = shape(ex);
  switch (op) {
    case "escalonamento":
      return [{ name: "matrix", label: "Forma escalonada", kind: "matrix", help: MATRIX_HELP }];
    case "rref": {
      const fields: FieldSpec[] = [];
      if (partes.includes("rref")) {
        fields.push({ name: "matrix", label: "Forma escalonada reduzida", kind: "matrix", help: MATRIX_HELP });
      }
      if (partes.includes("posto")) fields.push({ name: "rank", label: "Posto", kind: "int" });
      if (partes.includes("nulidade")) {
        fields.push({ name: "nullity", label: "Nulidade", kind: "int", help: "Colunas menos o posto." });
      }
      return fields;
    }
    case "posto":
      return [{ name: "rank", label: "Posto", kind: "int" }];
    case "classificacao":
      return [{ name: "kind", label: "O sistema é", kind: "kind" }];
    case "solucao": {
      const vars = variableNames(ex);
      const possible = onlyIf("kind", "SI");
      return [
        { name: "kind", label: "O sistema é", kind: "kind" },
        {
          name: "particular",
          label: `Uma solução particular (${vars.join(", ")})`,
          kind: "vector",
          length: vars.length,
          help: "Valores separados por vírgula, na ordem das incógnitas.",
          showIf: possible,
        },
        {
          name: "directions",
          label: "Direções (uma por variável livre)",
          kind: "vectors",
          length: vars.length,
          optional: true,
          help: "Um vetor por linha. Deixe vazio se o sistema for SPD.",
          showIf: possible,
        },
      ];
    }
    case "inversa":
      return [
        { name: "invertible", label: "A matriz é invertível?", kind: "yesno" },
        { name: "inverse", label: "Inversa", kind: "matrix", help: MATRIX_HELP, showIf: onlyIf("invertible", "nao") },
      ];
    // ---------- aulas 10–17 ----------
    case "combinacao":
      return [
        { name: "is_combination", label: "w é combinação linear dos vetores?", kind: "yesno" },
        {
          name: "coefficients",
          label: `Coeficientes α₁, …, α${coef === 1 ? "₁" : "ₖ"} (um por vetor)`,
          kind: "vector",
          length: coef,
          help: "Separados por vírgula, na ordem dos vetores. Qualquer combinação que dê w vale.",
          showIf: onlyIf("is_combination", "nao"),
        },
      ];
    case "li":
      return [
        { name: "independent", label: "Os vetores são LI?", kind: "yesno" },
        {
          name: "relation",
          label: "Uma relação α₁v₁ + ⋯ + αₖvₖ = 0 com algum α ≠ 0",
          kind: "vector",
          length: coef,
          help: "Os coeficientes α, separados por vírgula. Qualquer relação não trivial vale.",
          showIf: onlyIf("independent", "sim"),
        },
      ];
    case "gera":
      return [{ name: "spans", label: `Os vetores geram ℝ${superscript(rows)}?`, kind: "yesno" }];
    case "base":
      return [
        { name: "dimension", label: "Dimensão de W", kind: "int" },
        {
          name: "basis",
          label: "Uma base de W",
          kind: "vectors",
          length: rows,
          optional: true,
          help: `${VECTORS_HELP} Qualquer base de W vale.`,
        },
      ];
    case "nucleo-imagem":
      return [
        {
          name: "kernel",
          label: "Uma base do núcleo",
          kind: "vectors",
          length: coef,
          optional: true,
          help: `${VECTORS_HELP} Deixe vazio se Ker T = {0}.`,
        },
        { name: "image", label: "Uma base da imagem", kind: "vectors", length: rows, optional: true, help: VECTORS_HELP },
      ];
    case "injetora":
      return [{ name: "injective", label: "T é injetora?", kind: "yesno" }];
    case "sobrejetora":
      return [{ name: "surjective", label: "T é sobrejetora?", kind: "yesno" }];
    case "imagem-vetor":
      return [{ name: "vector", label: "T(v)", kind: "vector", length: rows, help: "Coordenadas separadas por vírgula." }];
    case "matriz-tl":
    case "mudanca-base":
    case "composicao":
    case "matriz-canonica":
      return [{ name: "matrix", label: "Matriz", kind: "matrix", help: MATRIX_HELP }];
    default:
      throw new AnswerError(`tipo de exercício desconhecido: ${String(op)}`);
  }
}

function superscript(n: number): string {
  const digits = "⁰¹²³⁴⁵⁶⁷⁸⁹";
  return String(n)
    .split("")
    .map((d) => digits[Number(d)])
    .join("");
}

export function isVisible(field: FieldSpec, fields: Fields): boolean {
  if (!field.showIf) return true;
  return !field.showIf.notIn.includes(fields[field.showIf.field] ?? "");
}

function required(fields: Fields, spec: FieldSpec): string {
  const v = (fields[spec.name] ?? "").trim();
  if (!v && !spec.optional) throw new AnswerError(`Preencha: ${spec.label.toLowerCase()}.`);
  return v;
}

function matrix(text: string, label: string): MatrixJson {
  try {
    return parseMatrixText(text);
  } catch (e) {
    throw new AnswerError(`${label}: ${(e as MatrixTextError).message}.`);
  }
}

function vector(text: string, n: number, label: string): string[] {
  const parts = text
    .replace(/[()]/g, " ")
    .split(/[\s,;]+/)
    .filter(Boolean);
  if (parts.length !== n) throw new AnswerError(`${label}: são ${n} valores.`);
  try {
    return parts.map(parseScalar);
  } catch (e) {
    throw new AnswerError(`${label}: ${(e as MatrixTextError).message}.`);
  }
}

/** Monta a `resposta` da tentativa a partir dos campos preenchidos. */
export function buildAnswer(ex: Exercise, fields: Fields): Record<string, unknown> {
  const out: Record<string, unknown> = {};
  for (const spec of answerFields(ex)) {
    if (!isVisible(spec, fields)) continue;
    const v = required(fields, spec);
    const n = spec.length ?? variableNames(ex).length;
    switch (spec.kind) {
      case "self":
        out.self_assessment = v === "sim";
        break;
      case "matrix":
        out[spec.name] = matrix(v, spec.label);
        break;
      case "int":
        if (!/^-?\d+$/.test(v)) throw new AnswerError(`${spec.label}: use um número inteiro.`);
        out[spec.name] = Number(v);
        break;
      case "kind":
        if (!["SPD", "SPI", "SI"].includes(v)) throw new AnswerError("Escolha SPD, SPI ou SI.");
        out.kind = v;
        break;
      case "yesno":
        out[spec.name] = v === "sim";
        break;
      case "vector":
        out[spec.name] = vector(v, n, spec.label);
        break;
      case "vectors":
        out[spec.name] = v
          .split(/\r?\n/)
          .map((l) => l.trim())
          .filter(Boolean)
          .map((l, i) => vector(l, n, `${spec.label}, vetor ${i + 1}`));
        break;
    }
  }
  return out;
}
